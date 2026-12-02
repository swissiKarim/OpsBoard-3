"""Integration tests for US-04: Incidents REST API endpoints."""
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


@pytest.fixture(scope="module")
def client():
    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    db_url = f"sqlite:///{db_path}"
    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override_get_db():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    engine.dispose()
    os.unlink(db_path)


@pytest.fixture(scope="module")
def service_id(client):
    r = client.post("/api/services/", json={"name": "US04-Svc", "description": "", "team": ""})
    assert r.status_code == 201
    return r.json()["id"]


# ---------------------------------------------------------------------------
# AC-1: POST /api/incidents returns 201; SEV1 → service outage
# ---------------------------------------------------------------------------


class TestAC1CreateIncident:
    def test_create_returns_201(self, client, service_id):
        r = client.post("/api/incidents/", json={
            "title": "SEV1 incident", "service_id": service_id,
            "severity": "SEV1", "description": "critical",
        })
        assert r.status_code == 201

    def test_sev1_causes_service_outage(self, client, service_id):
        # Ensure a SEV1 incident exists (created in test above or create new)
        client.post("/api/incidents/", json={
            "title": "SEV1 outage", "service_id": service_id,
            "severity": "SEV1", "description": "",
        })
        r = client.get(f"/api/services/{service_id}")
        assert r.status_code == 200
        assert r.json()["status"] == "outage"

    def test_create_with_missing_title_returns_422(self, client, service_id):
        r = client.post("/api/incidents/", json={
            "title": "", "service_id": service_id, "severity": "SEV1",
        })
        assert r.status_code == 422

    def test_create_with_invalid_severity_returns_422(self, client, service_id):
        r = client.post("/api/incidents/", json={
            "title": "bad sev", "service_id": service_id, "severity": "SEV9",
        })
        assert r.status_code == 422

    def test_create_with_unknown_service_returns_404(self, client):
        r = client.post("/api/incidents/", json={
            "title": "no service", "service_id": 999999, "severity": "SEV1",
        })
        assert r.status_code == 404


# ---------------------------------------------------------------------------
# AC-2: Resolving last open incident → service operational
# ---------------------------------------------------------------------------


class TestAC2ResolveIncident:
    def test_resolve_last_open_sets_service_operational(self, client):
        # Fresh service with no incidents
        svc = client.post("/api/services/", json={"name": "ResolveTest", "description": "", "team": ""}).json()
        svc_id = svc["id"]

        inc = client.post("/api/incidents/", json={
            "title": "resolve me", "service_id": svc_id,
            "severity": "SEV1", "description": "",
        }).json()
        inc_id = inc["id"]

        # open -> investigating -> resolved
        r1 = client.post(f"/api/incidents/{inc_id}/status",
                         json={"new_status": "investigating", "comment": "looking"})
        assert r1.status_code == 200

        r2 = client.post(f"/api/incidents/{inc_id}/status",
                         json={"new_status": "resolved", "comment": "fixed"})
        assert r2.status_code == 200

        svc_r = client.get(f"/api/services/{svc_id}")
        assert svc_r.status_code == 200
        assert svc_r.json()["status"] == "operational"


# ---------------------------------------------------------------------------
# AC-3: Invalid transition → 422
# ---------------------------------------------------------------------------


class TestAC3InvalidTransition:
    def test_resolved_to_open_returns_422(self, client):
        svc = client.post("/api/services/", json={"name": "TransSvc", "description": "", "team": ""}).json()
        inc = client.post("/api/incidents/", json={
            "title": "transition test", "service_id": svc["id"],
            "severity": "SEV2", "description": "",
        }).json()
        inc_id = inc["id"]
        client.post(f"/api/incidents/{inc_id}/status", json={"new_status": "investigating", "comment": "x"})
        client.post(f"/api/incidents/{inc_id}/status", json={"new_status": "resolved", "comment": "done"})

        r = client.post(f"/api/incidents/{inc_id}/status", json={"new_status": "open", "comment": "reopen"})
        assert r.status_code == 422

    def test_open_to_resolved_returns_422(self, client):
        svc = client.post("/api/services/", json={"name": "TransSvc2", "description": "", "team": ""}).json()
        inc = client.post("/api/incidents/", json={
            "title": "skip transition", "service_id": svc["id"],
            "severity": "SEV3", "description": "",
        }).json()
        r = client.post(f"/api/incidents/{inc['id']}/status", json={"new_status": "resolved", "comment": "skip"})
        assert r.status_code == 422


# ---------------------------------------------------------------------------
# AC-4: GET /api/incidents/{id} returns timeline with >= 1 entry
# ---------------------------------------------------------------------------


class TestAC4Timeline:
    def test_get_incident_has_timeline(self, client, service_id):
        inc = client.post("/api/incidents/", json={
            "title": "timeline inc", "service_id": service_id,
            "severity": "SEV3", "description": "",
        }).json()
        r = client.get(f"/api/incidents/{inc['id']}")
        assert r.status_code == 200
        body = r.json()
        assert "timeline" in body
        assert len(body["timeline"]) >= 1

    def test_timeline_grows_with_transitions(self, client, service_id):
        inc = client.post("/api/incidents/", json={
            "title": "grow timeline", "service_id": service_id,
            "severity": "SEV2", "description": "",
        }).json()
        inc_id = inc["id"]
        client.post(f"/api/incidents/{inc_id}/status", json={"new_status": "investigating", "comment": "a"})
        r = client.get(f"/api/incidents/{inc_id}")
        assert len(r.json()["timeline"]) >= 2


# ---------------------------------------------------------------------------
# AC-5: GET /api/incidents supports all filters; unknown id → 404
# ---------------------------------------------------------------------------


class TestAC5FiltersAndNotFound:
    def test_list_returns_items_key(self, client):
        r = client.get("/api/incidents/")
        assert r.status_code == 200
        assert "items" in r.json()

    def test_filter_by_status(self, client):
        r = client.get("/api/incidents/?status=open")
        assert r.status_code == 200
        assert "items" in r.json()

    def test_filter_by_severity(self, client):
        r = client.get("/api/incidents/?severity=SEV1")
        assert r.status_code == 200
        assert "items" in r.json()

    def test_filter_by_service_id(self, client, service_id):
        r = client.get(f"/api/incidents/?service_id={service_id}")
        assert r.status_code == 200
        assert "items" in r.json()

    def test_filter_by_search(self, client, service_id):
        client.post("/api/incidents/", json={
            "title": "unique-search-term-xyz", "service_id": service_id,
            "severity": "SEV3", "description": "",
        })
        r = client.get("/api/incidents/?search=unique-search-term-xyz")
        assert r.status_code == 200
        body = r.json()
        assert "items" in body
        assert any("unique-search-term-xyz" in i["title"] for i in body["items"])

    def test_filter_by_page(self, client):
        r = client.get("/api/incidents/?page=1")
        assert r.status_code == 200
        assert "items" in r.json()

    def test_unknown_incident_id_returns_404(self, client):
        r = client.get("/api/incidents/999999999")
        assert r.status_code == 404


# ---------------------------------------------------------------------------
# AC-6: All endpoints appear in OpenAPI schema
# ---------------------------------------------------------------------------


class TestAC6OpenAPISchema:
    def test_openapi_schema_accessible(self, client):
        r = client.get("/openapi.json")
        assert r.status_code == 200

    def test_post_incidents_in_schema(self, client):
        schema = client.get("/openapi.json").json()
        paths = schema["paths"]
        assert "/api/incidents/" in paths
        assert "post" in paths["/api/incidents/"]

    def test_get_incidents_in_schema(self, client):
        schema = client.get("/openapi.json").json()
        paths = schema["paths"]
        assert "get" in paths["/api/incidents/"]

    def test_get_incident_by_id_in_schema(self, client):
        schema = client.get("/openapi.json").json()
        paths = schema["paths"]
        assert "/api/incidents/{incident_id}" in paths
        assert "get" in paths["/api/incidents/{incident_id}"]

    def test_put_incident_in_schema(self, client):
        schema = client.get("/openapi.json").json()
        paths = schema["paths"]
        assert "put" in paths["/api/incidents/{incident_id}"]

    def test_delete_incident_in_schema(self, client):
        schema = client.get("/openapi.json").json()
        paths = schema["paths"]
        assert "delete" in paths["/api/incidents/{incident_id}"]

    def test_status_transition_in_schema(self, client):
        schema = client.get("/openapi.json").json()
        paths = schema["paths"]
        assert "/api/incidents/{incident_id}/status" in paths
        assert "post" in paths["/api/incidents/{incident_id}/status"]

    def test_docs_accessible(self, client):
        r = client.get("/docs")
        assert r.status_code == 200


# ---------------------------------------------------------------------------
# PUT /api/incidents/{id} — update title, severity, description
# ---------------------------------------------------------------------------


class TestPutIncident:
    def test_put_updates_title_severity_description(self, client, service_id):
        inc = client.post("/api/incidents/", json={
            "title": "Original title", "service_id": service_id,
            "severity": "SEV1", "description": "original",
        }).json()
        r = client.put(f"/api/incidents/{inc['id']}", json={
            "title": "Updated title",
            "severity": "SEV2",
            "description": "updated description",
        })
        assert r.status_code == 200
        body = r.json()
        assert body["title"] == "Updated title"
        assert body["severity"] == "SEV2"
        assert body["description"] == "updated description"
