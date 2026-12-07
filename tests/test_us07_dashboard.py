"""Tests for US-07: Dashboard page — KPI tiles, chart, recent incidents."""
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


@pytest.fixture(scope="module")
def seeded_client(tmp_db):
    """Client with seed data: services and incidents pre-created."""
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
        # Create services and incidents via API
        svc_id = c.post("/api/services/", json={"name": "Alpha", "description": "d", "team": "ops"}).json()["id"]
        # Open incident (non-resolved)
        c.post("/api/incidents/", json={"title": "Open Inc", "service_id": svc_id, "severity": "SEV1", "description": ""})
        # Resolved incident
        inc2 = c.post("/api/incidents/", json={"title": "Resolved Inc", "service_id": svc_id, "severity": "SEV2", "description": ""}).json()
        c.post(f"/api/incidents/{inc2['id']}/status", json={"status": "investigating", "comment": "looking"})
        c.post(f"/api/incidents/{inc2['id']}/status", json={"status": "resolved", "comment": "done"})
        yield c
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# AC-1: GET / returns 200 with required KPI testids
# ---------------------------------------------------------------------------


def test_dashboard_returns_200(client):
    r = client.get("/")
    assert r.status_code == 200


def test_dashboard_has_kpi_open_incidents(client):
    r = client.get("/")
    assert 'data-testid="kpi-open-incidents"' in r.text


def test_dashboard_has_kpi_degraded_services(client):
    r = client.get("/")
    assert 'data-testid="kpi-degraded-services"' in r.text


def test_dashboard_has_kpi_mean_resolution(client):
    r = client.get("/")
    assert 'data-testid="kpi-mean-resolution"' in r.text


# ---------------------------------------------------------------------------
# AC-2: Inline SVG chart with data-testid="chart-incidents-per-day"
# ---------------------------------------------------------------------------


def test_chart_testid_present(client):
    r = client.get("/")
    assert 'data-testid="chart-incidents-per-day"' in r.text


def test_chart_is_svg_element(client):
    r = client.get("/")
    text = r.text
    idx = text.find('data-testid="chart-incidents-per-day"')
    assert idx != -1, "chart-incidents-per-day testid not found"
    # The testid appears on the <svg> tag itself
    tag_start = text.rfind("<svg", 0, idx + 10)
    assert tag_start != -1, "<svg> element with testid not found"


def test_chart_has_rect_bars(client):
    r = client.get("/")
    assert "<rect" in r.text, "SVG bar chart must have <rect> elements"


def test_chart_no_external_library(client):
    r = client.get("/")
    for cdn in ["chart.js", "chartjs", "d3.js", "highcharts", "plotly", "echarts"]:
        assert cdn not in r.text.lower(), f"External chart library reference found: {cdn}"


# ---------------------------------------------------------------------------
# AC-3: recent-incidents-list shows last 5 with title, status badge, severity
# ---------------------------------------------------------------------------


def test_recent_incidents_list_testid(client):
    r = client.get("/")
    assert 'data-testid="recent-incidents-list"' in r.text


def test_recent_incidents_shows_incidents(seeded_client):
    r = seeded_client.get("/")
    assert 'data-testid="recent-incidents-list"' in r.text
    # At least one incident should appear
    assert "Open Inc" in r.text or "Resolved Inc" in r.text


def test_recent_incidents_limited_to_5(tmp_db):
    """Create 8 incidents and verify only 5 appear in recent list."""
    import app.main as _main
    engine, _ = tmp_db
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    orig_sl = _main.SessionLocal
    _main.SessionLocal = TestingSessionLocal
    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as c:
            svc_id = c.post("/api/services/", json={"name": "RecentSvc", "description": "", "team": "ops"}).json()["id"]
            titles = [f"RecentInc-{i}" for i in range(8)]
            for t in titles:
                c.post("/api/incidents/", json={"title": t, "service_id": svc_id, "severity": "SEV3", "description": ""})

            r = c.get("/")
            text = r.text
            list_start = text.find('data-testid="recent-incidents-list"')
            section = text[list_start:] if list_start != -1 else text
            count = sum(1 for t in titles if t in section)
            assert count <= 5, f"Recent list shows {count} incidents, expected at most 5"
    finally:
        _main.SessionLocal = orig_sl
        app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# AC-4: After seeding, KPI tiles show non-zero values and chart has bars
# ---------------------------------------------------------------------------


def test_kpi_open_incidents_renders_numeric_value(tmp_db):
    """The KPI tile renders a numeric value from the DB (non-zero when incidents exist)."""
    import re
    engine, _ = tmp_db
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    # Patch SessionLocal in main so the HTML route uses the test DB
    import app.main as _main
    orig_sl = _main.SessionLocal
    _main.SessionLocal = TestingSessionLocal
    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as c:
            svc_id = c.post("/api/services/", json={"name": "KPISvc", "description": "", "team": "ops"}).json()["id"]
            c.post("/api/incidents/", json={"title": "KPI Inc", "service_id": svc_id, "severity": "SEV1", "description": ""})
            r = c.get("/")
            text = r.text
            idx = text.find('data-testid="kpi-open-incidents"')
            assert idx != -1
            snippet = text[idx: idx + 300]
            nums = re.findall(r'<div class="kpi-value">(\d+)</div>', snippet)
            assert nums and int(nums[0]) >= 1, f"Expected >=1 open incidents: {snippet!r}"
    finally:
        _main.SessionLocal = orig_sl
        app.dependency_overrides.clear()


def test_chart_has_bars_always(client):
    """Chart always renders <rect> bars (even with count=0, min bar height ensures rects)."""
    r = client.get("/")
    assert "<rect" in r.text, "Chart should have <rect> bar elements"


# ---------------------------------------------------------------------------
# Services page: search-input and filter-status present (SC-1 basis)
# ---------------------------------------------------------------------------


def test_services_page_returns_200(client):
    r = client.get("/services")
    assert r.status_code == 200


def test_services_page_has_search_input(client):
    r = client.get("/services")
    assert 'data-testid="search-input"' in r.text


def test_services_page_has_filter_status(client):
    r = client.get("/services")
    assert 'data-testid="filter-status"' in r.text


def test_services_search_updates_url(client):
    r = client.get("/services?search=Pay")
    assert r.status_code == 200
    # The search value should be reflected in the input
    assert 'value="Pay"' in r.text or "Pay" in r.text


def test_api_services_status_filter_returns_200(client):
    r = client.get("/api/services?status=operational")
    assert r.status_code == 200
    body = r.json()
    assert "items" in body
    # All returned items should have operational status
    for item in body["items"]:
        assert item["status"] == "operational"


def test_services_pagination_next_visible_with_many_services(tmp_db):
    """Create >20 services and verify pagination-next appears."""
    import app.main as _main
    engine, _ = tmp_db
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    orig_sl = _main.SessionLocal
    _main.SessionLocal = TestingSessionLocal
    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as c:
            for i in range(25):
                c.post("/api/services/", json={"name": f"PagSvc-{i:02d}", "description": "", "team": "ops"})
            r = c.get("/services")
            assert r.status_code == 200
            assert 'data-testid="pagination-next"' in r.text
    finally:
        _main.SessionLocal = orig_sl
        app.dependency_overrides.clear()
