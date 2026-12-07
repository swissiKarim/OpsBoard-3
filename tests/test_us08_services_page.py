"""Unit tests for US-08: Services list page (GET /services)."""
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
# AC-1: GET /services returns 200 and renders filter-status + search-input
# ---------------------------------------------------------------------------


def test_services_page_returns_200(client):
    r = client.get("/services")
    assert r.status_code == 200


def test_services_page_has_filter_status(client):
    r = client.get("/services")
    assert 'data-testid="filter-status"' in r.text


def test_services_page_has_search_input(client):
    r = client.get("/services")
    assert 'data-testid="search-input"' in r.text


def test_services_page_is_html(client):
    r = client.get("/services")
    assert "text/html" in r.headers["content-type"]


# ---------------------------------------------------------------------------
# AC-2: URL params ?status=outage and ?search=api are reflected in HTML
# ---------------------------------------------------------------------------


def test_services_page_status_param_reflected(client):
    r = client.get("/services?status=outage")
    assert r.status_code == 200
    # 'outage' option should be selected
    assert 'value="outage"' in r.text
    assert "selected" in r.text


def test_services_page_search_param_reflected(client):
    r = client.get("/services?search=api")
    assert r.status_code == 200
    assert 'value="api"' in r.text


def test_services_page_status_filters_results(client):
    # Create a service (no open incidents → operational)
    client.post("/api/services/", json={"name": "OpSvc", "team": "ops"})
    r = client.get("/services?status=outage")
    assert r.status_code == 200
    # operational service should not appear under outage filter
    assert "OpSvc" not in r.text


def test_services_page_search_filters_results(client):
    client.post("/api/services/", json={"name": "ApiGateway", "team": "platform"})
    r = client.get("/services?search=ApiGateway")
    assert r.status_code == 200
    assert "ApiGateway" in r.text


def test_services_page_search_no_match(client):
    r = client.get("/services?search=xyzzy_no_match_ever")
    assert r.status_code == 200
    # Should show empty state
    assert "No services found" in r.text


# ---------------------------------------------------------------------------
# AC-3: Pagination controls appear when > 20 services; ?page=2 works
# ---------------------------------------------------------------------------


def test_services_page_pagination_controls_appear(client):
    # Create enough services to trigger pagination (need > 20 total)
    for i in range(22):
        client.post("/api/services/", json={"name": f"PagSvc-{i:03d}", "team": "pag"})
    r = client.get("/services")
    assert r.status_code == 200
    assert 'data-testid="pagination-next"' in r.text


def test_services_page_page2_returns_200(client):
    r = client.get("/services?page=2")
    assert r.status_code == 200


def test_services_page_page2_has_prev(client):
    r = client.get("/services?page=2")
    assert 'data-testid="pagination-prev"' in r.text


# ---------------------------------------------------------------------------
# AC-4: Empty state rendered when no services match
# ---------------------------------------------------------------------------


def test_services_page_empty_state_on_no_match(client):
    r = client.get("/services?search=absolutely_no_match_zz99")
    assert r.status_code == 200
    assert "No services found" in r.text


def test_services_page_empty_state_has_clear_link(client):
    r = client.get("/services?search=absolutely_no_match_zz99")
    assert "Clear filters" in r.text or "/services" in r.text


# ---------------------------------------------------------------------------
# AC-5: Status badges have both color indicator (badge-dot) and text label
# ---------------------------------------------------------------------------


def test_services_page_badge_has_dot_and_text(client):
    client.post("/api/services/", json={"name": "BadgeSvc", "team": "badge-team"})
    r = client.get("/services")
    assert r.status_code == 200
    assert "badge-dot" in r.text
    # At least one status text label present
    assert any(label in r.text for label in ["Operational", "Degraded", "Outage"])


def test_services_page_badge_class_present(client):
    r = client.get("/services")
    assert any(cls in r.text for cls in [
        "badge-operational", "badge-degraded", "badge-outage"
    ])


# ---------------------------------------------------------------------------
# AC-5 (api): POST /api/services with empty name returns 422
# ---------------------------------------------------------------------------


def test_api_post_empty_name_returns_422(client):
    r = client.post("/api/services/", json={"name": ""})
    assert r.status_code == 422


def test_api_post_whitespace_name_returns_422(client):
    r = client.post("/api/services/", json={"name": "   "})
    assert r.status_code == 422
