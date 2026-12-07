"""Unit tests for US-12: Incident detail page and status transitions."""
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
    with TestClient(app, follow_redirects=True) as c:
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
        "title": "Test incident",
        "service_id": service["id"],
        "severity": "SEV2",
        "description": "Some description",
    })
    assert resp.status_code == 201
    return resp.json()


# ---------------------------------------------------------------------------
# AC-1: GET /incidents/{id} returns 200 and renders incident-timeline
# ---------------------------------------------------------------------------


def test_detail_page_200_and_timeline(client, incident):
    resp = client.get(f"/incidents/{incident['id']}")
    assert resp.status_code == 200
    assert 'data-testid="incident-timeline"' in resp.text


def test_detail_page_shows_incident_title(client, incident):
    resp = client.get(f"/incidents/{incident['id']}")
    assert resp.status_code == 200
    assert "Test incident" in resp.text


def test_detail_page_shows_timeline_entries(client, incident):
    """The initial 'Incident created' timeline entry must appear."""
    resp = client.get(f"/incidents/{incident['id']}")
    assert resp.status_code == 200
    assert "Incident created" in resp.text


def test_detail_page_404_for_missing(client):
    resp = client.get("/incidents/99999")
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# AC-2: status-transition-button advances status and new timeline entry appears
# ---------------------------------------------------------------------------


def test_transition_button_present_for_open(client, incident):
    resp = client.get(f"/incidents/{incident['id']}")
    assert resp.status_code == 200
    assert 'data-testid="status-transition-button"' in resp.text


def test_transition_advances_status(client, incident):
    """POST transition with comment → redirect back; timeline shows new entry."""
    resp = client.post(
        f"/incidents/{incident['id']}/transition",
        data={"comment": "Investigating now", "to_status": "investigating"},
    )
    assert resp.status_code == 200  # follow_redirects=True, ends at detail page
    assert "investigating" in resp.text.lower()
    assert "Investigating now" in resp.text


def test_transition_creates_timeline_entry(client, incident):
    """After transition the new comment appears in the timeline."""
    client.post(
        f"/incidents/{incident['id']}/transition",
        data={"comment": "My transition comment", "to_status": "investigating"},
    )
    resp = client.get(f"/incidents/{incident['id']}")
    assert "My transition comment" in resp.text


# ---------------------------------------------------------------------------
# AC-3: status-transition-button absent when incident is resolved
# ---------------------------------------------------------------------------


def test_transition_button_absent_when_resolved(client, incident):
    """Advance through all states; resolved detail page has no transition button."""
    inc_id = incident["id"]
    client.post(f"/incidents/{inc_id}/transition",
                data={"comment": "looking", "to_status": "investigating"})
    client.post(f"/incidents/{inc_id}/transition",
                data={"comment": "fixed", "to_status": "resolved"})
    resp = client.get(f"/incidents/{inc_id}")
    assert resp.status_code == 200
    assert 'data-testid="status-transition-button"' not in resp.text


# ---------------------------------------------------------------------------
# AC-4: Resolving last open incident makes service operational
# ---------------------------------------------------------------------------


def test_resolve_last_incident_makes_service_operational(client, service):
    """Create SEV1 incident → resolve it → service API returns operational."""
    inc_resp = client.post("/api/incidents/", json={
        "title": "SEV1 inc",
        "service_id": service["id"],
        "severity": "SEV1",
        "description": "",
    })
    assert inc_resp.status_code == 201
    inc_id = inc_resp.json()["id"]

    # Service is now outage
    svc_resp = client.get(f"/api/services/{service['id']}")
    assert svc_resp.json()["status"] == "outage"

    # Advance to investigating
    client.post(f"/incidents/{inc_id}/transition",
                data={"comment": "looking", "to_status": "investigating"})
    # Advance to resolved
    client.post(f"/incidents/{inc_id}/transition",
                data={"comment": "done", "to_status": "resolved"})

    # Service should now be operational
    svc_resp = client.get(f"/api/services/{service['id']}")
    assert svc_resp.json()["status"] == "operational"


# ---------------------------------------------------------------------------
# AC-5: Submitting without comment shows inline validation error
# ---------------------------------------------------------------------------


def test_no_comment_shows_validation_error(client, incident):
    """POST with empty comment → 422; page re-renders with error and comment input."""
    resp = client.post(
        f"/incidents/{incident['id']}/transition",
        data={"comment": "", "to_status": "investigating"},
    )
    assert resp.status_code == 422
    assert 'data-testid="status-comment-input"' in resp.text
    assert "comment" in resp.text.lower()


def test_whitespace_comment_shows_validation_error(client, incident):
    resp = client.post(
        f"/incidents/{incident['id']}/transition",
        data={"comment": "   ", "to_status": "investigating"},
    )
    assert resp.status_code == 422
    assert "comment" in resp.text.lower()


# ---------------------------------------------------------------------------
# AC-6: Toast notification — verified via ?toast= param in redirect
# ---------------------------------------------------------------------------


def test_successful_transition_redirects_with_toast_param(client, incident):
    """After a successful transition the redirect URL contains ?toast=."""
    # Use a client that does NOT follow redirects to inspect the Location header
    with TestClient(app, follow_redirects=False) as nc:
        from app.database import get_db as _get_db
        # Use same override
        engine = create_engine(
            f"sqlite:///{tempfile.mkstemp(suffix='.db')[1]}",
            connect_args={"check_same_thread": False},
        )
        Base.metadata.create_all(bind=engine)
        TSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)

        def _override():
            db = TSession()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[_get_db] = _override

        # Create service + incident in this new db
        svc = nc.post("/api/services/", json={"name": "ToastSvc", "description": "", "team": ""}).json()
        inc = nc.post("/api/incidents/", json={
            "title": "Toast inc", "service_id": svc["id"], "severity": "SEV2", "description": ""
        }).json()

        resp = nc.post(
            f"/incidents/{inc['id']}/transition",
            data={"comment": "done", "to_status": "investigating"},
        )
        assert resp.status_code == 303
        assert "toast=" in resp.headers["location"]

    app.dependency_overrides.clear()


def test_detail_page_contains_toast_script(client, incident):
    """The detail page always contains the toast trigger script."""
    resp = client.get(f"/incidents/{incident['id']}")
    assert "showToast" in resp.text
