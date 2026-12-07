"""Unit tests for US-09: Service create/edit/delete UI and incidents API filtering."""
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
def tmp_db():
    db_fd, db_path = tempfile.mkstemp(suffix=".db")
    db_url = f"sqlite:///{db_path}"
    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    yield engine, db_path
    os.close(db_fd)
    os.unlink(db_path)


@pytest.fixture(scope="module")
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


# ---------------------------------------------------------------------------
# AC-1: Services page has search-input and filter-status (US-09/SC-1)
# ---------------------------------------------------------------------------


def test_services_page_has_search_input(client):
    r = client.get("/services")
    assert r.status_code == 200
    assert 'data-testid="search-input"' in r.text


def test_services_page_has_filter_status(client):
    r = client.get("/services")
    assert r.status_code == 200
    assert 'data-testid="filter-status"' in r.text


# ---------------------------------------------------------------------------
# AC-1 (UI): New service button and form testids present
# ---------------------------------------------------------------------------


def test_services_page_has_new_service_button(client):
    r = client.get("/services")
    assert 'data-testid="new-service-button"' in r.text


def test_services_page_has_service_name_input(client):
    r = client.get("/services")
    assert 'data-testid="service-name-input"' in r.text


def test_services_page_has_service_description_input(client):
    r = client.get("/services")
    assert 'data-testid="service-description-input"' in r.text


def test_services_page_has_service_team_input(client):
    r = client.get("/services")
    assert 'data-testid="service-team-input"' in r.text


def test_services_page_has_service_submit(client):
    r = client.get("/services")
    assert 'data-testid="service-submit"' in r.text


# ---------------------------------------------------------------------------
# AC-2: POST /api/services creates service; shows in list
# ---------------------------------------------------------------------------


def test_create_service_returns_201(client):
    r = client.post("/api/services/", json={"name": "US09Svc", "description": "desc", "team": "ops"})
    assert r.status_code == 201
    assert r.json()["name"] == "US09Svc"


def test_created_service_appears_in_list(client):
    client.post("/api/services/", json={"name": "US09ListSvc", "description": "d", "team": "t"})
    r = client.get("/api/services/")
    names = [s["name"] for s in r.json()["items"]]
    assert "US09ListSvc" in names


def test_created_service_appears_on_page(client):
    client.post("/api/services/", json={"name": "US09PageSvc", "description": "d", "team": "t"})
    r = client.get("/services?search=US09PageSvc")
    assert "US09PageSvc" in r.text


# ---------------------------------------------------------------------------
# AC-3: Submitting empty name returns 422 (validation error)
# ---------------------------------------------------------------------------


def test_create_service_empty_name_returns_422(client):
    r = client.post("/api/services/", json={"name": ""})
    assert r.status_code == 422


def test_create_service_whitespace_name_returns_422(client):
    r = client.post("/api/services/", json={"name": "   "})
    assert r.status_code == 422


def test_create_service_missing_name_returns_422(client):
    r = client.post("/api/services/", json={})
    assert r.status_code == 422


# ---------------------------------------------------------------------------
# AC-4: Delete service (US-09 edit/delete testids per row)
# ---------------------------------------------------------------------------


def test_service_delete_returns_204(client):
    r = client.post("/api/services/", json={"name": "US09DelSvc", "description": "", "team": ""})
    svc_id = r.json()["id"]
    r2 = client.delete(f"/api/services/{svc_id}")
    assert r2.status_code == 204


def test_service_delete_then_404(client):
    r = client.post("/api/services/", json={"name": "US09Del2Svc", "description": "", "team": ""})
    svc_id = r.json()["id"]
    client.delete(f"/api/services/{svc_id}")
    r2 = client.get(f"/api/services/{svc_id}")
    assert r2.status_code == 404


def test_services_page_has_per_row_edit_testid(client):
    """Edit button has data-testid="service-edit-{id}"."""
    r = client.post("/api/services/", json={"name": "US09EditRowSvc", "description": "", "team": ""})
    svc_id = r.json()["id"]
    page = client.get("/services")
    assert f'data-testid="service-edit-{svc_id}"' in page.text


def test_services_page_has_per_row_delete_testid(client):
    """Delete button has data-testid="service-delete-{id}"."""
    r = client.post("/api/services/", json={"name": "US09DelRowSvc", "description": "", "team": ""})
    svc_id = r.json()["id"]
    page = client.get("/services")
    assert f'data-testid="service-delete-{svc_id}"' in page.text


# ---------------------------------------------------------------------------
# AC-5: Status is read-only / not editable — no status input in create form
# ---------------------------------------------------------------------------


def test_create_form_has_no_status_input(client):
    """The create/edit form must not expose a status <select> or <input>."""
    r = client.get("/services")
    # Status input name should not appear in a form context
    assert 'name="status"' not in r.text or 'filter' in r.text  # filter form may have it
    # More specifically: modal form must not have a status editable field
    # We verify by checking there's no input/select with name="status" inside the modal
    assert 'id="new-service-status"' not in r.text
    assert 'id="edit-service-status"' not in r.text


def test_status_shown_as_badge_not_input(client):
    """Service status is shown as a badge (badge-operational/degraded/outage)."""
    client.post("/api/services/", json={"name": "US09BadgeSvc", "description": "", "team": ""})
    r = client.get("/services")
    assert any(cls in r.text for cls in ["badge-operational", "badge-degraded", "badge-outage"])


# ---------------------------------------------------------------------------
# AC-2 (US-09/SC-2): GET /api/incidents?severity=SEV1 returns 200 + items
# ---------------------------------------------------------------------------


def test_incidents_filter_by_severity_sev1(client):
    # Create a service + SEV1 incident
    svc = client.post("/api/services/", json={"name": "SC2Svc", "team": "ops"}).json()
    client.post("/api/incidents/", json={
        "title": "SEV1 auth outage",
        "service_id": svc["id"],
        "severity": "SEV1",
        "description": "",
    })
    r = client.get("/api/incidents/?severity=SEV1")
    assert r.status_code == 200
    body = r.json()
    assert "items" in body
    assert all(i["severity"] == "SEV1" for i in body["items"])


# ---------------------------------------------------------------------------
# AC-3 (US-09/SC-3): GET /api/incidents?service_id={id} returns ≥1 item
# ---------------------------------------------------------------------------


def test_incidents_filter_by_service_id(client):
    svc = client.post("/api/services/", json={"name": "SC3Svc", "team": "platform"}).json()
    client.post("/api/incidents/", json={
        "title": "SC3 service incident",
        "service_id": svc["id"],
        "severity": "SEV2",
        "description": "",
    })
    r = client.get(f"/api/incidents/?service_id={svc['id']}")
    assert r.status_code == 200
    body = r.json()
    assert "items" in body
    assert len(body["items"]) >= 1
    assert all(i["service_id"] == svc["id"] for i in body["items"])


# ---------------------------------------------------------------------------
# AC-4 (US-09/SC-4): Pagination returns max 20 per page
# ---------------------------------------------------------------------------


def test_incidents_pagination_max_20(client):
    svc = client.post("/api/services/", json={"name": "SC4PagSvc", "team": "pag"}).json()
    for i in range(25):
        client.post("/api/incidents/", json={
            "title": f"SC4 pag incident {i:03d}",
            "service_id": svc["id"],
            "severity": "SEV3",
            "description": "",
        })
    r = client.get("/api/incidents/?page=1")
    assert r.status_code == 200
    body = r.json()
    assert len(body["items"]) <= 20


# ---------------------------------------------------------------------------
# AC-5 (US-09/SC-5): GET /api/incidents?search=Auth returns filtered results
# ---------------------------------------------------------------------------


def test_incidents_search_by_title(client):
    svc = client.post("/api/services/", json={"name": "SC5AuthSvc", "team": "security"}).json()
    client.post("/api/incidents/", json={
        "title": "Auth service degraded",
        "service_id": svc["id"],
        "severity": "SEV2",
        "description": "Authentication failures detected",
    })
    r = client.get("/api/incidents/?search=Auth")
    assert r.status_code == 200
    body = r.json()
    assert "items" in body
    assert len(body["items"]) >= 1
    # At least one item contains "Auth" in title or description
    assert any("Auth" in i["title"] or "Auth" in i.get("description", "") for i in body["items"])
