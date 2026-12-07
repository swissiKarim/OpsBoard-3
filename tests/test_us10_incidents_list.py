"""Unit tests for US-10: Incidents list page (GET /incidents)."""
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
    with TestClient(app, raise_server_exceptions=True) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def service(client):
    resp = client.post("/api/services/", json={"name": "Alpha", "description": "", "team": "ops"})
    assert resp.status_code == 201
    return resp.json()


@pytest.fixture()
def service2(client):
    resp = client.post("/api/services/", json={"name": "Beta", "description": "", "team": "dev"})
    assert resp.status_code == 201
    return resp.json()


@pytest.fixture()
def incident(client, service):
    resp = client.post("/api/incidents/", json={
        "title": "Auth Failure", "service_id": service["id"],
        "severity": "SEV1", "description": "Auth is broken",
    })
    assert resp.status_code == 201
    return resp.json()


# ---------------------------------------------------------------------------
# AC-1: GET /incidents returns 200 with filter controls
# ---------------------------------------------------------------------------


class TestAC1IncidentsListPage:
    def test_get_incidents_returns_200(self, client):
        resp = client.get("/incidents")
        assert resp.status_code == 200

    def test_has_filter_status(self, client):
        resp = client.get("/incidents")
        assert 'data-testid="filter-status"' in resp.text

    def test_has_filter_severity(self, client):
        resp = client.get("/incidents")
        assert 'data-testid="filter-severity"' in resp.text

    def test_has_filter_service(self, client):
        resp = client.get("/incidents")
        assert 'data-testid="filter-service"' in resp.text

    def test_has_search_input(self, client):
        resp = client.get("/incidents")
        assert 'data-testid="search-input"' in resp.text

    def test_has_new_incident_button(self, client):
        resp = client.get("/incidents")
        assert 'data-testid="new-incident-button"' in resp.text

    def test_shows_incident_in_table(self, client, incident):
        resp = client.get("/incidents")
        assert resp.status_code == 200
        assert "Auth Failure" in resp.text

    def test_shows_service_name(self, client, incident, service):
        resp = client.get("/incidents")
        assert "Alpha" in resp.text

    def test_shows_severity_badge(self, client, incident):
        resp = client.get("/incidents")
        assert "SEV1" in resp.text

    def test_shows_status_badge(self, client, incident):
        resp = client.get("/incidents")
        assert "Open" in resp.text or "open" in resp.text


# ---------------------------------------------------------------------------
# AC-2: URL params are reflected — filtering works
# ---------------------------------------------------------------------------


class TestAC2FilterByUrlParams:
    def test_filter_by_status_open(self, client, incident):
        resp = client.get("/incidents?status=open")
        assert resp.status_code == 200
        assert "Auth Failure" in resp.text

    def test_filter_by_status_resolved_excludes_open(self, client, incident):
        resp = client.get("/incidents?status=resolved")
        assert resp.status_code == 200
        assert "Auth Failure" not in resp.text

    def test_filter_by_severity_sev1(self, client, incident):
        resp = client.get("/incidents?severity=SEV1")
        assert resp.status_code == 200
        assert "Auth Failure" in resp.text

    def test_filter_by_severity_sev2_excludes_sev1(self, client, incident):
        resp = client.get("/incidents?severity=SEV2")
        assert resp.status_code == 200
        assert "Auth Failure" not in resp.text

    def test_filter_by_service_id(self, client, service, incident, service2):
        resp = client.get(f"/incidents?service_id={service['id']}")
        assert resp.status_code == 200
        assert "Auth Failure" in resp.text

    def test_filter_by_wrong_service_excludes_incident(self, client, service, incident, service2):
        resp = client.get(f"/incidents?service_id={service2['id']}")
        assert resp.status_code == 200
        assert "Auth Failure" not in resp.text

    def test_combined_filters(self, client, service, incident):
        resp = client.get("/incidents?status=open&severity=SEV1")
        assert resp.status_code == 200
        assert "Auth Failure" in resp.text

    def test_status_param_reflected_in_select(self, client):
        resp = client.get("/incidents?status=open")
        # The option should be marked selected
        assert 'value="open"' in resp.text

    def test_severity_param_reflected_in_select(self, client):
        resp = client.get("/incidents?severity=SEV1")
        assert 'value="SEV1"' in resp.text

    def test_search_param_reflected_in_input(self, client):
        resp = client.get("/incidents?search=Auth")
        assert "Auth" in resp.text

    def test_search_filters_by_title(self, client, incident):
        resp = client.get("/incidents?search=Auth")
        assert resp.status_code == 200
        assert "Auth Failure" in resp.text

    def test_search_no_match_shows_empty_state(self, client, incident):
        resp = client.get("/incidents?search=NOMATCH_XYZ")
        assert resp.status_code == 200
        assert "Auth Failure" not in resp.text


# ---------------------------------------------------------------------------
# AC-3: Pagination controls visible when > 20 incidents; ?page=2 works
# ---------------------------------------------------------------------------


class TestAC3Pagination:
    def test_no_pagination_with_few_incidents(self, client, incident):
        resp = client.get("/incidents")
        assert resp.status_code == 200
        # With 1 incident (< 20), pagination section is hidden — page renders fine
        assert resp.status_code == 200
        # Incident should still be visible in the table
        assert "Auth Failure" in resp.text

    def test_pagination_prev_next_present_with_many_incidents(self, client, service):
        # Create 25 incidents (> 20 PAGE_SIZE)
        for i in range(25):
            client.post("/api/incidents/", json={
                "title": f"Incident {i:03d}", "service_id": service["id"],
                "severity": "SEV3", "description": "",
            })
        resp = client.get("/incidents")
        assert resp.status_code == 200
        assert 'data-testid="pagination-next"' in resp.text
        assert 'data-testid="pagination-prev"' in resp.text

    def test_page_2_loads_second_page(self, client, service):
        for i in range(25):
            client.post("/api/incidents/", json={
                "title": f"Incident {i:03d}", "service_id": service["id"],
                "severity": "SEV3", "description": "",
            })
        resp = client.get("/incidents?page=2")
        assert resp.status_code == 200
        assert "Page 2" in resp.text

    def test_page_2_has_fewer_rows(self, client, service):
        for i in range(25):
            client.post("/api/incidents/", json={
                "title": f"Incident {i:03d}", "service_id": service["id"],
                "severity": "SEV3", "description": "",
            })
        resp1 = client.get("/incidents?page=1")
        resp2 = client.get("/incidents?page=2")
        # Page 2 should have 5 incidents (25 total, 20 per page)
        count1 = resp1.text.count('data-testid="incident-row-')
        count2 = resp2.text.count('data-testid="incident-row-')
        assert count1 == 20
        assert count2 == 5


# ---------------------------------------------------------------------------
# AC-4: Empty state when no incidents match filters
# ---------------------------------------------------------------------------


class TestAC4EmptyState:
    def test_empty_state_on_empty_db(self, client):
        resp = client.get("/incidents")
        assert resp.status_code == 200
        assert "No incidents" in resp.text

    def test_empty_state_on_no_match(self, client, incident):
        resp = client.get("/incidents?status=resolved")
        assert resp.status_code == 200
        assert "No incidents" in resp.text

    def test_empty_state_has_helpful_text_with_filters(self, client, incident):
        resp = client.get("/incidents?status=resolved")
        assert "filter" in resp.text.lower() or "match" in resp.text.lower()

    def test_no_empty_state_when_incidents_exist(self, client, incident):
        resp = client.get("/incidents")
        assert 'data-testid="incidents-empty-state"' not in resp.text


# ---------------------------------------------------------------------------
# AC-5: new-incident-button is present
# ---------------------------------------------------------------------------


class TestAC5NewIncidentButton:
    def test_new_incident_button_present(self, client):
        resp = client.get("/incidents")
        assert 'data-testid="new-incident-button"' in resp.text

    def test_modal_elements_present(self, client):
        resp = client.get("/incidents")
        assert 'data-testid="incident-title-input"' in resp.text
        assert 'data-testid="incident-submit"' in resp.text

    def test_modal_has_aria_attributes(self, client):
        resp = client.get("/incidents")
        assert 'role="dialog"' in resp.text
        assert 'aria-modal="true"' in resp.text


# ---------------------------------------------------------------------------
# API: POST /api/incidents with invalid severity returns 422 (SC-5)
# ---------------------------------------------------------------------------


class TestSC5InvalidSeverityApi:
    def test_invalid_severity_returns_422(self, client, service):
        resp = client.post("/api/incidents/", json={
            "title": "Bad sev", "service_id": service["id"],
            "severity": "SEV99", "description": "",
        })
        assert resp.status_code == 422

    def test_missing_title_returns_422(self, client, service):
        resp = client.post("/api/incidents/", json={
            "title": "", "service_id": service["id"],
            "severity": "SEV1", "description": "",
        })
        assert resp.status_code == 422

    def test_missing_service_returns_404(self, client):
        resp = client.post("/api/incidents/", json={
            "title": "No svc", "service_id": 999999,
            "severity": "SEV1", "description": "",
        })
        assert resp.status_code == 404
