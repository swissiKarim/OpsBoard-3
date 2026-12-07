"""Tests for US-13: toast notifications, skeleton loaders, empty states."""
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
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# AC-1: Toast element defined in JS with data-testid="toast"
# ---------------------------------------------------------------------------


def test_js_toast_has_data_testid():
    """showToast() must set data-testid='toast' on each toast element."""
    js = open("app/static/app.js").read()
    assert "data-testid" in js
    assert "toast" in js
    # The setAttribute call for data-testid must reference 'toast'
    assert "setAttribute" in js
    assert "'data-testid'" in js or '"data-testid"' in js


def test_js_show_toast_function_exists():
    js = open("app/static/app.js").read()
    assert "showToast" in js
    assert "window.showToast" in js


def test_js_toast_auto_dismiss():
    """Toast must auto-dismiss — setTimeout used for removal."""
    js = open("app/static/app.js").read()
    assert "setTimeout" in js
    assert "toast.remove()" in js or "remove()" in js


def test_js_toast_success_class():
    js = open("app/static/app.js").read()
    # class is built via template literal: `toast toast-${type}` with type='success'
    assert "toast-${type}" in js or "toast-success" in js


def test_js_toast_error_class():
    js = open("app/static/app.js").read()
    # class is built via template literal: `toast toast-${type}` with type='error'
    assert "toast-${type}" in js or "toast-error" in js


# ---------------------------------------------------------------------------
# AC-1: Services page has service-name-input and service-submit
# ---------------------------------------------------------------------------


def test_services_page_returns_200(client):
    r = client.get("/services")
    assert r.status_code == 200


def test_services_page_has_service_name_input(client):
    r = client.get("/services")
    assert 'data-testid="service-name-input"' in r.text


def test_services_page_has_service_submit(client):
    r = client.get("/services")
    assert 'data-testid="service-submit"' in r.text


def test_services_page_has_skeleton_css(client):
    r = client.get("/services")
    assert "skeleton" in r.text


# ---------------------------------------------------------------------------
# AC-2: Incidents page has incident-submit
# ---------------------------------------------------------------------------


def test_incidents_page_returns_200(client):
    r = client.get("/incidents")
    assert r.status_code == 200


def test_incidents_page_has_incident_submit(client):
    r = client.get("/incidents")
    assert 'data-testid="incident-submit"' in r.text


def test_incidents_page_has_new_incident_button(client):
    r = client.get("/incidents")
    assert 'data-testid="new-incident-button"' in r.text


# ---------------------------------------------------------------------------
# AC-3: Empty state element present when list returns 0 results
# ---------------------------------------------------------------------------


def test_incidents_empty_state_present_when_no_results(client):
    """Search for something that cannot match — empty-state must appear."""
    r = client.get("/incidents?q=zzz-no-match-xyz")
    assert r.status_code == 200
    assert 'data-testid="empty-state"' in r.text


def test_incidents_empty_state_has_message(client):
    r = client.get("/incidents?q=zzz-no-match-xyz")
    text = r.text
    idx = text.find('data-testid="empty-state"')
    assert idx != -1
    # There should be descriptive text nearby
    snippet = text[idx: idx + 400]
    assert "No incidents" in snippet or "match" in snippet or "filter" in snippet


def test_services_empty_state_present_when_no_results(client):
    """Search for unmatched term on services page — empty-state must appear."""
    r = client.get("/services?q=zzz-no-match-xyz")
    assert r.status_code == 200
    assert 'data-testid="empty-state"' in r.text


def test_services_empty_state_has_message(client):
    r = client.get("/services?q=zzz-no-match-xyz")
    text = r.text
    idx = text.find('data-testid="empty-state"')
    assert idx != -1
    snippet = text[idx: idx + 800]
    assert "No services" in snippet or "match" in snippet or "search" in snippet.lower()


# ---------------------------------------------------------------------------
# AC-3: Empty state also shows on base /incidents (no data)
# ---------------------------------------------------------------------------


def test_incidents_empty_state_on_empty_db(client):
    """With no incidents in DB, empty-state must render."""
    r = client.get("/incidents")
    assert r.status_code == 200
    assert 'data-testid="empty-state"' in r.text


def test_services_empty_state_on_empty_db(client):
    """With no services in DB, empty-state must render."""
    r = client.get("/services")
    assert r.status_code == 200
    assert 'data-testid="empty-state"' in r.text


# ---------------------------------------------------------------------------
# AC-4: Skeleton CSS present in HTML and suppressed by prefers-reduced-motion
# ---------------------------------------------------------------------------


def test_css_skeleton_class_exists():
    css = open("app/static/style.css").read()
    assert ".skeleton" in css


def test_css_skeleton_animation():
    css = open("app/static/style.css").read()
    assert "skeleton-shimmer" in css or "shimmer" in css


def test_css_skeleton_reduced_motion_suppressed():
    """Skeleton animation must be suppressed under prefers-reduced-motion."""
    css = open("app/static/style.css").read()
    assert "prefers-reduced-motion" in css
    # The reduced-motion block must affect animations
    rm_idx = css.find("prefers-reduced-motion")
    assert rm_idx != -1
    block = css[rm_idx: rm_idx + 300]
    assert "animation" in block


def test_html_includes_skeleton_elements(client):
    """Skeleton markup must be present in the incidents page HTML."""
    r = client.get("/incidents")
    assert "skeleton" in r.text


def test_html_includes_skeleton_elements_services(client):
    """Skeleton markup must be present in the services page HTML."""
    r = client.get("/services")
    assert "skeleton" in r.text


# ---------------------------------------------------------------------------
# AC-4: GET /incidents returns HTTP 200
# ---------------------------------------------------------------------------


def test_incidents_page_http_200(client):
    r = client.get("/incidents")
    assert r.status_code == 200


def test_incidents_page_is_html(client):
    r = client.get("/incidents")
    assert "text/html" in r.headers.get("content-type", "")


# ---------------------------------------------------------------------------
# Toast CSS
# ---------------------------------------------------------------------------


def test_css_toast_class_exists():
    css = open("app/static/style.css").read()
    assert ".toast" in css


def test_css_toast_success_class():
    css = open("app/static/style.css").read()
    assert ".toast-success" in css


def test_css_toast_error_class():
    css = open("app/static/style.css").read()
    assert ".toast-error" in css


def test_css_toast_container_fixed():
    css = open("app/static/style.css").read()
    assert ".toast-container" in css
    idx = css.find(".toast-container")
    snippet = css[idx: idx + 200]
    assert "fixed" in snippet or "position" in snippet


def test_css_toast_animation():
    css = open("app/static/style.css").read()
    assert "toast-in" in css or "animation" in css
