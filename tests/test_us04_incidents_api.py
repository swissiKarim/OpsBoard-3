"""Unit tests for US-04: Incidents REST API endpoints and status transitions."""
from __future__ import annotations

import os
import tempfile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def tmp_db():
    db_fd, db_path = tempfile.mkstemp(suffix=".db")
    db_url = f"sqlite:///{db_path}"
    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    yield engine, db_path
    os.close(db_fd)
    os.unlink(db_path)


@pytest.fixture()
def client(tmp_db):
    engine, _ = tmp_db
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def service(client):
    resp = client.post("/api/services/", json={"name": "TestSvc", "description": "", "team": "ops"})
    assert resp.status_code == 201
    return resp.json()


@pytest.fixture()
def incident(client, service):
    resp = client.post("/api/incidents/", json={
        "title": "Test incident", "service_id": service["id"],
        "severity": "SEV2", "description": "desc",
    })
    assert resp.status_code == 201
    return resp.json()


# ---------------------------------------------------------------------------
# AC-1: POST /api/incidents with SEV1 returns 201; service becomes outage
# ---------------------------------------------------------------------------


class TestAC1CreateIncident:
    def test_post_valid_body_returns_201(self, client, service):
        resp = client.post("/api/incidents/", json={
            "title": "SEV1 incident", "service_id": service["id"],
            "severity": "SEV1", "description": "",
        })
        assert resp.status_code == 201

    def test_sev1_causes_service_outage(self, client, service):
        client.post("/api/incidents/", json={
            "title": "SEV1 incident", "service_id": service["id"],
            "severity": "SEV1", "description": "",
        })
        svc_resp = client.get(f"/api/services/{service['id']}")
        assert svc_resp.status_code == 200
        assert svc_resp.json()["status"] == "outage"

    def test_post_invalid_severity_returns_422(self, client, service):
        resp = client.post("/api/incidents/", json={
            "title": "bad", "service_id": service["id"],
            "severity": "INVALID", "description": "",
        })
        assert resp.status_code == 422

    def test_post_unknown_service_returns_404(self, client):
        resp = client.post("/api/incidents/", json={
            "title": "bad", "service_id": 999999,
            "severity": "SEV1", "description": "",
        })
        assert resp.status_code == 404


# ---------------------------------------------------------------------------
# AC-2: Resolving last open incident sets service back to operational
# ---------------------------------------------------------------------------


class TestAC2ResolveIncident:
    def test_resolve_last_open_sets_operational(self, client, service):
        # Create SEV1 incident (causes outage)
        inc_resp = client.post("/api/incidents/", json={
            "title": "SEV1", "service_id": service["id"],
            "severity": "SEV1", "description": "",
        })
        inc_id = inc_resp.json()["id"]
        # Transition to resolved
        client.post(f"/api/incidents/{inc_id}/status", json={"status": "investigating", "comment": "a"})
        resolve_resp = client.post(f"/api/incidents/{inc_id}/status", json={"status": "resolved", "comment": "b"})
        assert resolve_resp.status_code == 200
        # Service must be operational
        svc_resp = client.get(f"/api/services/{service['id']}")
        assert svc_resp.json()["status"] == "operational"

    def test_resolve_returns_200_with_resolved_status(self, client, service):
        inc_resp = client.post("/api/incidents/", json={
            "title": "To resolve", "service_id": service["id"],
            "severity": "SEV2", "description": "",
        })
        inc_id = inc_resp.json()["id"]
        client.post(f"/api/incidents/{inc_id}/status", json={"status": "investigating", "comment": "a"})
        resp = client.post(f"/api/incidents/{inc_id}/status", json={"status": "resolved", "comment": "done"})
        assert resp.status_code == 200
        assert resp.json()["status"] == "resolved"


# ---------------------------------------------------------------------------
# AC-3: Invalid status transition returns 422
# ---------------------------------------------------------------------------


class TestAC3InvalidTransition:
    def test_resolved_to_open_returns_422(self, client, service):
        inc_resp = client.post("/api/incidents/", json={
            "title": "To resolve", "service_id": service["id"],
            "severity": "SEV2", "description": "",
        })
        inc_id = inc_resp.json()["id"]
        client.post(f"/api/incidents/{inc_id}/status", json={"status": "investigating", "comment": "a"})
        client.post(f"/api/incidents/{inc_id}/status", json={"status": "resolved", "comment": "b"})
        # Attempt resolved -> open (invalid)
        resp = client.post(f"/api/incidents/{inc_id}/status", json={"status": "open", "comment": "reopen"})
        assert resp.status_code == 422

    def test_open_to_resolved_returns_422(self, client, service):
        inc_resp = client.post("/api/incidents/", json={
            "title": "Skip step", "service_id": service["id"],
            "severity": "SEV3", "description": "",
        })
        inc_id = inc_resp.json()["id"]
        # open -> resolved is invalid (must go through investigating)
        resp = client.post(f"/api/incidents/{inc_id}/status", json={"status": "resolved", "comment": "skip"})
        assert resp.status_code == 422

    def test_resolved_to_investigating_returns_422(self, client, service):
        inc_resp = client.post("/api/incidents/", json={
            "title": "Inv test", "service_id": service["id"],
            "severity": "SEV3", "description": "",
        })
        inc_id = inc_resp.json()["id"]
        client.post(f"/api/incidents/{inc_id}/status", json={"status": "investigating", "comment": "a"})
        client.post(f"/api/incidents/{inc_id}/status", json={"status": "resolved", "comment": "b"})
        resp = client.post(f"/api/incidents/{inc_id}/status", json={"status": "investigating", "comment": "again"})
        assert resp.status_code == 422


# ---------------------------------------------------------------------------
# AC-4: GET /api/incidents/{id} returns full timeline
# ---------------------------------------------------------------------------


class TestAC4Timeline:
    def test_get_incident_returns_timeline_key(self, client, incident):
        resp = client.get(f"/api/incidents/{incident['id']}")
        assert resp.status_code == 200
        body = resp.json()
        assert "timeline" in body

    def test_timeline_has_at_least_one_entry(self, client, incident):
        resp = client.get(f"/api/incidents/{incident['id']}")
        assert len(resp.json()["timeline"]) >= 1

    def test_timeline_grows_with_transitions(self, client, service):
        inc_resp = client.post("/api/incidents/", json={
            "title": "Timeline growth", "service_id": service["id"],
            "severity": "SEV2", "description": "",
        })
        inc_id = inc_resp.json()["id"]
        client.post(f"/api/incidents/{inc_id}/status", json={"status": "investigating", "comment": "step1"})
        resp = client.get(f"/api/incidents/{inc_id}")
        assert len(resp.json()["timeline"]) >= 2

    def test_timeline_entries_have_required_fields(self, client, incident):
        resp = client.get(f"/api/incidents/{incident['id']}")
        for entry in resp.json()["timeline"]:
            for field in ("id", "actor", "comment", "timestamp", "from_status", "to_status"):
                assert field in entry, f"missing field {field} in timeline entry"


# ---------------------------------------------------------------------------
# AC-5: GET /api/incidents supports all filters; unknown id returns 404
# ---------------------------------------------------------------------------


class TestAC5FiltersAndNotFound:
    def test_list_returns_items_key(self, client):
        resp = client.get("/api/incidents/")
        assert resp.status_code == 200
        assert "items" in resp.json()

    def test_filter_by_status(self, client, incident):
        resp = client.get("/api/incidents/?status=open")
        assert resp.status_code == 200
        assert "items" in resp.json()

    def test_filter_by_severity(self, client, incident):
        resp = client.get("/api/incidents/?severity=SEV2")
        assert resp.status_code == 200
        assert "items" in resp.json()

    def test_filter_by_service_id(self, client, service, incident):
        resp = client.get(f"/api/incidents/?service_id={service['id']}")
        assert resp.status_code == 200
        assert len(resp.json()["items"]) >= 1

    def test_filter_by_search(self, client, incident):
        resp = client.get("/api/incidents/?search=Test")
        assert resp.status_code == 200
        assert "items" in resp.json()

    def test_filter_by_page(self, client):
        resp = client.get("/api/incidents/?page=1")
        assert resp.status_code == 200
        assert "items" in resp.json()

    def test_unknown_incident_id_returns_404(self, client):
        resp = client.get("/api/incidents/999999")
        assert resp.status_code == 404

    def test_all_filters_combined(self, client, service, incident):
        resp = client.get(f"/api/incidents/?status=open&severity=SEV2&service_id={service['id']}&search=Test&page=1")
        assert resp.status_code == 200
        assert "items" in resp.json()


# ---------------------------------------------------------------------------
# AC-6: PUT /api/incidents/{id} updates title, severity, description
# ---------------------------------------------------------------------------


class TestPutIncident:
    def test_put_updates_title_severity_description(self, client, incident):
        resp = client.put(f"/api/incidents/{incident['id']}", json={
            "title": "Updated title",
            "severity": "SEV2",
            "description": "updated desc",
        })
        assert resp.status_code == 200
        body = resp.json()
        assert body["title"] == "Updated title"
        assert body["severity"] == "SEV2"
        assert body["description"] == "updated desc"

    def test_put_unknown_id_returns_404(self, client):
        resp = client.put("/api/incidents/999999", json={"title": "x"})
        assert resp.status_code == 404

    def test_patch_still_works(self, client, incident):
        resp = client.patch(f"/api/incidents/{incident['id']}", json={"title": "Patched"})
        assert resp.status_code == 200
        assert resp.json()["title"] == "Patched"


# ---------------------------------------------------------------------------
# AC-6 (OpenAPI): all endpoints appear in /docs / openapi.json
# ---------------------------------------------------------------------------


class TestOpenAPISchema:
    def test_openapi_has_incidents_paths(self, client):
        resp = client.get("/openapi.json")
        assert resp.status_code == 200
        paths = resp.json()["paths"]
        assert "/api/incidents/" in paths
        assert "/api/incidents/{incident_id}" in paths
        assert "/api/incidents/{incident_id}/status" in paths

    def test_openapi_has_post_create(self, client):
        resp = client.get("/openapi.json")
        paths = resp.json()["paths"]
        assert "post" in paths["/api/incidents/"]

    def test_openapi_has_get_list(self, client):
        resp = client.get("/openapi.json")
        paths = resp.json()["paths"]
        assert "get" in paths["/api/incidents/"]

    def test_openapi_has_put_update(self, client):
        resp = client.get("/openapi.json")
        paths = resp.json()["paths"]
        assert "put" in paths["/api/incidents/{incident_id}"]

    def test_openapi_has_delete(self, client):
        resp = client.get("/openapi.json")
        paths = resp.json()["paths"]
        assert "delete" in paths["/api/incidents/{incident_id}"]

    def test_openapi_has_status_transition(self, client):
        resp = client.get("/openapi.json")
        paths = resp.json()["paths"]
        assert "post" in paths["/api/incidents/{incident_id}/status"]
