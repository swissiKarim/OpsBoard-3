"""Unit tests for US-06: layout shell, design system, dark mode."""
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
# AC-1: Dashboard page title contains "OpsBoard"
# ---------------------------------------------------------------------------


def test_dashboard_returns_200(client):
    r = client.get("/")
    assert r.status_code == 200


def test_dashboard_title_contains_opsboard(client):
    r = client.get("/")
    assert "OpsBoard" in r.text


def test_dashboard_html_title_tag(client):
    r = client.get("/")
    # <title> tag must include OpsBoard
    assert "<title>" in r.text
    # Find the title value
    import re
    match = re.search(r"<title>(.*?)</title>", r.text, re.DOTALL)
    assert match, "No <title> tag found"
    assert "OpsBoard" in match.group(1)


# ---------------------------------------------------------------------------
# AC-2: Sidebar with nav links is rendered
# ---------------------------------------------------------------------------


def test_sidebar_element_present(client):
    r = client.get("/")
    assert 'id="sidebar"' in r.text or "sidebar" in r.text


def test_sidebar_nav_dashboard_link(client):
    r = client.get("/")
    assert 'data-testid="nav-dashboard"' in r.text


def test_sidebar_nav_services_link(client):
    r = client.get("/")
    assert 'data-testid="nav-services"' in r.text


def test_sidebar_nav_incidents_link(client):
    r = client.get("/")
    assert 'data-testid="nav-incidents"' in r.text


def test_sidebar_has_aside_element(client):
    r = client.get("/")
    assert "<aside" in r.text


# ---------------------------------------------------------------------------
# AC-3: Dashboard KPI cards are present
# ---------------------------------------------------------------------------


def test_kpi_open_incidents_testid(client):
    r = client.get("/")
    assert 'data-testid="kpi-open-incidents"' in r.text


def test_kpi_degraded_services_testid(client):
    r = client.get("/")
    assert 'data-testid="kpi-degraded-services"' in r.text


# ---------------------------------------------------------------------------
# AC-4: Inline SVG bar chart for incidents per day
# ---------------------------------------------------------------------------


def test_chart_testid_present(client):
    r = client.get("/")
    assert 'data-testid="chart-incidents-per-day"' in r.text


def test_chart_contains_svg(client):
    r = client.get("/")
    # The SVG element itself carries the data-testid
    text = r.text
    chart_idx = text.find('data-testid="chart-incidents-per-day"')
    assert chart_idx != -1
    # The testid is on the <svg> element itself
    svg_before = text.rfind("<svg", 0, chart_idx + 50)
    assert svg_before != -1, "No <svg> element found with chart testid"


def test_chart_contains_rect_bars(client):
    r = client.get("/")
    # SVG bar chart uses <rect> elements for bars
    assert "<rect" in r.text


# ---------------------------------------------------------------------------
# AC-5: Recent incidents list is present
# ---------------------------------------------------------------------------


def test_recent_incidents_testid(client):
    r = client.get("/")
    assert 'data-testid="recent-incidents-list"' in r.text


# ---------------------------------------------------------------------------
# AC-6: Mean resolution time KPI element is present
# ---------------------------------------------------------------------------


def test_mean_resolution_testid(client):
    r = client.get("/")
    assert 'data-testid="kpi-mean-resolution"' in r.text


# ---------------------------------------------------------------------------
# Topbar elements (search + theme toggle)
# ---------------------------------------------------------------------------


def test_search_input_testid(client):
    r = client.get("/")
    assert 'data-testid="search-input"' in r.text


def test_theme_toggle_testid(client):
    r = client.get("/")
    assert 'data-testid="theme-toggle"' in r.text


def test_theme_toggle_is_button(client):
    r = client.get("/")
    # Must be a <button> for accessibility
    import re
    matches = re.findall(r'<button[^>]*data-testid="theme-toggle"[^>]*>', r.text)
    assert matches, "theme-toggle must be a <button>"


# ---------------------------------------------------------------------------
# Static assets — no CDN references
# ---------------------------------------------------------------------------


def test_no_cdn_in_html(client):
    r = client.get("/")
    text = r.text
    forbidden = ["cdn.jsdelivr.net", "unpkg.com", "cdnjs.cloudflare.com",
                 "fonts.googleapis.com", "ajax.googleapis.com"]
    for cdn in forbidden:
        assert cdn not in text, f"CDN reference found: {cdn}"


def test_static_stylesheet_linked(client):
    r = client.get("/")
    assert "/static/style.css" in r.text


def test_static_js_linked(client):
    r = client.get("/")
    assert "/static/app.js" in r.text


def test_static_css_served(client):
    r = client.get("/static/style.css")
    assert r.status_code == 200
    assert "text/css" in r.headers.get("content-type", "")


def test_static_js_served(client):
    r = client.get("/static/app.js")
    assert r.status_code == 200


# ---------------------------------------------------------------------------
# CSS design system checks (file content)
# ---------------------------------------------------------------------------


def test_css_has_custom_properties():
    css = open("app/static/style.css").read()
    assert "--color-bg" in css
    assert "--color-text" in css
    assert "--color-primary" in css


def test_css_has_dark_theme():
    css = open("app/static/style.css").read()
    assert '[data-theme="dark"]' in css


def test_css_has_reduced_motion():
    css = open("app/static/style.css").read()
    assert "prefers-reduced-motion" in css


def test_css_has_badge_classes():
    css = open("app/static/style.css").read()
    assert ".badge-operational" in css
    assert ".badge-degraded" in css
    assert ".badge-outage" in css


def test_css_has_spacing_vars():
    css = open("app/static/style.css").read()
    assert "--space-4" in css
    assert "--space-8" in css


def test_css_no_cdn():
    css = open("app/static/style.css").read()
    assert "cdn" not in css.lower()
    assert "googleapis" not in css


# ---------------------------------------------------------------------------
# JS: localStorage and theme logic present
# ---------------------------------------------------------------------------


def test_js_localstorage_theme():
    js = open("app/static/app.js").read()
    assert "localStorage" in js
    assert "opsboard-theme" in js


def test_js_toggle_theme_function():
    js = open("app/static/app.js").read()
    assert "toggleTheme" in js
    assert "applyTheme" in js


def test_js_sidebar_toggle():
    js = open("app/static/app.js").read()
    assert "initSidebar" in js
    assert "sidebar-toggle" in js


def test_js_no_cdn():
    js = open("app/static/app.js").read()
    assert "cdn" not in js.lower()


# ---------------------------------------------------------------------------
# Responsive: CSS media query for < 1024px
# ---------------------------------------------------------------------------


def test_css_responsive_sidebar():
    css = open("app/static/style.css").read()
    assert "1023px" in css or "1024px" in css
    assert "translateX(-100%)" in css


def test_css_sidebar_collapsible_class():
    css = open("app/static/style.css").read()
    assert ".sidebar.open" in css


# ---------------------------------------------------------------------------
# Semantic HTML
# ---------------------------------------------------------------------------


def test_base_has_main_element(client):
    r = client.get("/")
    assert "<main" in r.text


def test_base_has_header_element(client):
    r = client.get("/")
    assert "<header" in r.text


def test_search_input_has_label(client):
    r = client.get("/")
    # label for="global-search" must be present
    assert 'for="global-search"' in r.text


def test_theme_script_before_body(client):
    r = client.get("/")
    # Inline script in <head> to avoid FOUC
    head_end = r.text.find("</head>")
    script_idx = r.text.find("opsboard-theme")
    assert script_idx < head_end, "Theme script must be in <head> to avoid flash"
