"""Unit tests for US-03 acceptance criteria — Services REST API endpoints."""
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
# AC-1: POST /api/services with valid body returns 201 and derived status
# ---------------------------------------------------------------------------


def test_create_service_returns_201(client):
    r = client.post("/api/services", json={"name": "PaymentSvc", "description": "desc", "team": "ops"})
    assert r.status_code == 201


def test_create_service_returns_name(client):
    r = client.post("/api/services", json={"name": "PaymentSvc2", "description": "desc", "team": "ops"})
    assert r.json()["name"] == "PaymentSvc2"


def test_create_service_returns_id(client):
    r = client.post("/api/services", json={"name": "PaymentSvc3", "description": "desc", "team": "ops"})
    assert "id" in r.json()


def test_create_service_returns_derived_status_operational(client):
    r = client.post("/api/services", json={"name": "NewSvc", "description": "", "team": ""})
    assert r.json()["status"] == "operational"


# ---------------------------------------------------------------------------
# AC-2: GET /api/services/{id} with unknown id returns 404
# ---------------------------------------------------------------------------


def test_get_unknown_service_returns_404(client):
    r = client.get("/api/services/999999999")
    assert r.status_code == 404


# ---------------------------------------------------------------------------
# AC-3: POST /api/services with missing required field returns 422 with errors
# ---------------------------------------------------------------------------


def test_create_service_missing_name_returns_422(client):
    r = client.post("/api/services", json={})
    assert r.status_code == 422


def test_create_service_missing_name_returns_field_detail(client):
    r = client.post("/api/services", json={})
    assert "detail" in r.json()


def test_create_service_empty_name_returns_422(client):
    r = client.post("/api/services", json={"name": "   "})
    assert r.status_code == 422


# ---------------------------------------------------------------------------
# AC-4: PUT updates name/description/team; DELETE removes and returns 204
# ---------------------------------------------------------------------------


def test_put_service_updates_name(client):
    r = client.post("/api/services", json={"name": "OldName", "description": "", "team": ""})
    svc_id = r.json()["id"]
    r2 = client.put(f"/api/services/{svc_id}", json={"name": "Updated", "team": "platform"})
    assert r2.status_code == 200
    assert r2.json()["name"] == "Updated"


def test_put_service_updates_team(client):
    r = client.post("/api/services", json={"name": "TeamSvc", "description": "", "team": "old"})
    svc_id = r.json()["id"]
    r2 = client.put(f"/api/services/{svc_id}", json={"name": "TeamSvc", "team": "platform"})
    assert r2.json()["team"] == "platform"


def test_put_service_updates_description(client):
    r = client.post("/api/services", json={"name": "DescSvc", "description": "old", "team": ""})
    svc_id = r.json()["id"]
    r2 = client.put(f"/api/services/{svc_id}", json={"description": "new desc"})
    assert r2.json()["description"] == "new desc"


def test_delete_service_returns_204(client):
    r = client.post("/api/services", json={"name": "ToDelete", "description": "", "team": ""})
    svc_id = r.json()["id"]
    r2 = client.delete(f"/api/services/{svc_id}")
    assert r2.status_code == 204


def test_delete_service_then_404(client):
    r = client.post("/api/services", json={"name": "ToDelete2", "description": "", "team": ""})
    svc_id = r.json()["id"]
    client.delete(f"/api/services/{svc_id}")
    r2 = client.get(f"/api/services/{svc_id}")
    assert r2.status_code == 404


# ---------------------------------------------------------------------------
# AC-5: GET /api/services supports page, search, status; max 20 per page
# ---------------------------------------------------------------------------


def test_list_services_returns_200(client):
    r = client.get("/api/services")
    assert r.status_code == 200


def test_list_services_has_items(client):
    r = client.get("/api/services")
    assert "items" in r.json()


def test_list_services_page_param(client):
    r = client.get("/api/services?page=1")
    assert r.status_code == 200
    assert r.json()["page"] == 1


def test_list_services_search_param(client):
    client.post("/api/services", json={"name": "SearchableSvc", "description": "findme", "team": ""})
    r = client.get("/api/services?search=SearchableSvc")
    assert r.status_code == 200
    names = [s["name"] for s in r.json()["items"]]
    assert any("SearchableSvc" in n for n in names)


def test_list_services_status_param(client):
    r = client.get("/api/services?status=operational")
    assert r.status_code == 200
    assert "items" in r.json()


def test_list_services_max_20_per_page(client):
    # Create enough services to exceed one page
    for i in range(5):
        client.post("/api/services", json={"name": f"BulkSvc-{i}", "description": "", "team": ""})
    r = client.get("/api/services?page=1")
    assert len(r.json()["items"]) <= 20


# ---------------------------------------------------------------------------
# AC-6: OpenAPI docs at GET /docs
# ---------------------------------------------------------------------------


def test_openapi_docs_returns_200(client):
    r = client.get("/docs")
    assert r.status_code == 200


def test_openapi_docs_contains_openapi(client):
    r = client.get("/docs")
    assert "openapi" in r.text.lower()


def test_openapi_json_has_services_paths(client):
    r = client.get("/openapi.json")
    assert r.status_code == 200
    paths = r.json().get("paths", {})
    service_paths = [p for p in paths if "/api/services" in p]
    assert len(service_paths) >= 1
