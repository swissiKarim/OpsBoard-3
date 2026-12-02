"""Basic skeleton tests for US-01 acceptance criteria."""
import os
import tempfile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

from app import models
from app.database import Base, get_db
from app.main import app

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="session")
def tmp_db():
    """In-memory SQLite database for tests."""
    db_fd, db_path = tempfile.mkstemp(suffix=".db")
    db_url = f"sqlite:///{db_path}"
    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    yield engine, db_path
    os.close(db_fd)
    os.unlink(db_path)


@pytest.fixture(scope="session")
def client(tmp_db):
    """TestClient backed by the temporary database."""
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
# AC-1: GET /health returns HTTP 200
# ---------------------------------------------------------------------------


def test_health_returns_200(client):
    response = client.get("/health")
    assert response.status_code == 200


def test_health_returns_ok_body(client):
    response = client.get("/health")
    assert response.json()["status"] == "ok"


# ---------------------------------------------------------------------------
# AC-2: SQLAlchemy models exist and create_all() creates the tables
# ---------------------------------------------------------------------------


def test_models_exist():
    assert hasattr(models, "Service")
    assert hasattr(models, "Incident")
    assert hasattr(models, "TimelineEntry")


def test_create_all_creates_tables(tmp_db):
    engine, _ = tmp_db
    inspector = inspect(engine)
    table_names = inspector.get_table_names()
    assert "services" in table_names
    assert "incidents" in table_names
    assert "timeline_entries" in table_names


def test_service_columns(tmp_db):
    engine, _ = tmp_db
    inspector = inspect(engine)
    cols = {c["name"] for c in inspector.get_columns("services")}
    assert {"id", "name", "description", "team", "status"} <= cols


def test_incident_columns(tmp_db):
    engine, _ = tmp_db
    inspector = inspect(engine)
    cols = {c["name"] for c in inspector.get_columns("incidents")}
    assert {"id", "title", "description", "severity", "status", "service_id"} <= cols


def test_timeline_entry_columns(tmp_db):
    engine, _ = tmp_db
    inspector = inspect(engine)
    cols = {c["name"] for c in inspector.get_columns("timeline_entries")}
    assert {"id", "incident_id", "actor", "comment", "from_status", "to_status"} <= cols


# ---------------------------------------------------------------------------
# AC-3: app instance is a FastAPI app
# ---------------------------------------------------------------------------


def test_app_is_fastapi_instance():
    from fastapi import FastAPI

    assert isinstance(app, FastAPI)
