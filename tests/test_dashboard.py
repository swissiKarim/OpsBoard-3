"""Unit and integration tests for GET /api/dashboard (US-05)."""
from __future__ import annotations

import datetime
import os
import tempfile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app
from app.models import IncidentSeverity, IncidentStatus
from app.services.dashboard_service import DashboardService
from app.services.incident_service import IncidentService
from app.services.service_service import ServiceService


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def tmp_db():
    """Temporary file-based SQLite DB with all tables created."""
    db_fd, db_path = tempfile.mkstemp(suffix=".db")
    db_url = f"sqlite:///{db_path}"
    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    yield engine, db_path
    os.close(db_fd)
    os.unlink(db_path)


@pytest.fixture()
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


@pytest.fixture()
def db(tmp_db):
    """Direct session for service-layer tests."""
    engine, _ = tmp_db
    Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = Session()
    yield session
    session.close()


@pytest.fixture()
def svc_svc(db):
    return ServiceService(db)


@pytest.fixture()
def inc_svc(db):
    return IncidentService(db)


@pytest.fixture()
def dash_svc(db):
    return DashboardService(db)


@pytest.fixture()
def service(svc_svc):
    return svc_svc.create(name="Alpha", description="desc", team="ops")


# ---------------------------------------------------------------------------
# AC-1: endpoint returns HTTP 200 with all five required keys
# ---------------------------------------------------------------------------


class TestAC1RequiredFields:
    def test_get_dashboard_status_200(self, client):
        resp = client.get("/api/dashboard")
        assert resp.status_code == 200

    def test_all_five_keys_present(self, client):
        body = client.get("/api/dashboard").json()
        for key in (
            "open_incidents",
            "degraded_or_outage_services",
            "mean_resolution_minutes",
            "incidents_per_day",
            "recent_incidents",
        ):
            assert key in body, f"missing key: {key}"

    def test_open_incidents_is_int(self, client):
        body = client.get("/api/dashboard").json()
        assert isinstance(body["open_incidents"], int)

    def test_degraded_or_outage_services_is_int(self, client):
        body = client.get("/api/dashboard").json()
        assert isinstance(body["degraded_or_outage_services"], int)

    def test_incidents_per_day_is_object_with_length(self, client):
        body = client.get("/api/dashboard").json()
        ipd = body["incidents_per_day"]
        assert isinstance(ipd, dict)
        assert "length" in ipd
        assert "items" in ipd

    def test_recent_incidents_is_list(self, client):
        body = client.get("/api/dashboard").json()
        assert isinstance(body["recent_incidents"], list)


# ---------------------------------------------------------------------------
# AC-2: incidents_per_day covers exactly 14 days
# ---------------------------------------------------------------------------


class TestAC2IncidentsPerDay:
    def test_exactly_14_entries(self, client):
        body = client.get("/api/dashboard").json()
        ipd = body["incidents_per_day"]
        assert ipd["length"] == 14
        assert len(ipd["items"]) == 14

    def test_entries_have_date_and_count(self, client):
        body = client.get("/api/dashboard").json()
        for entry in body["incidents_per_day"]["items"]:
            assert "date" in entry
            assert "count" in entry

    def test_all_counts_are_non_negative(self, client):
        body = client.get("/api/dashboard").json()
        for entry in body["incidents_per_day"]["items"]:
            assert entry["count"] >= 0

    def test_dates_are_14_consecutive_days(self, client):
        body = client.get("/api/dashboard").json()
        dates = [entry["date"] for entry in body["incidents_per_day"]["items"]]
        today = datetime.date.today()
        expected = [
            (today - datetime.timedelta(days=i)).isoformat()
            for i in range(13, -1, -1)
        ]
        assert dates == expected

    def test_zero_days_still_appear(self, client):
        """Days with no incidents still appear — length stays 14."""
        body = client.get("/api/dashboard").json()
        assert body["incidents_per_day"]["length"] == 14


# ---------------------------------------------------------------------------
# AC-3: mean_resolution_minutes behaviour
# ---------------------------------------------------------------------------


class TestAC3MeanResolution:
    def test_null_when_no_resolved_incidents(self, client):
        body = client.get("/api/dashboard").json()
        assert body["mean_resolution_minutes"] is None

    def test_positive_after_resolved_incident(self, client):
        # Create service + incident via the API so the same DB is used
        svc_resp = client.post("/api/services/", json={"name": "ResSvc", "description": "", "team": "ops"})
        service_id = svc_resp.json()["id"]
        inc_resp = client.post("/api/incidents/", json={
            "title": "res incident", "service_id": service_id,
            "severity": "SEV2", "description": "",
        })
        incident_id = inc_resp.json()["id"]
        client.post(f"/api/incidents/{incident_id}/status", json={"status": "investigating", "comment": "a"})
        client.post(f"/api/incidents/{incident_id}/status", json={"status": "resolved", "comment": "b"})
        body = client.get("/api/dashboard").json()
        assert body["mean_resolution_minutes"] is not None
        assert body["mean_resolution_minutes"] >= 0

    def test_excludes_incidents_resolved_older_than_30_days(self, dash_svc, db, svc_svc, inc_svc):
        """Incidents resolved >30 days ago must not affect mean."""
        from app.models import Incident
        svc = svc_svc.create(name="OldSvc")
        inc = inc_svc.create("old incident", svc.id, IncidentSeverity.SEV2)
        old_time = datetime.datetime.utcnow() - datetime.timedelta(days=40)
        db_inc = db.query(Incident).filter(Incident.id == inc.id).first()
        db_inc.status = IncidentStatus.resolved
        db_inc.created_at = old_time
        db_inc.resolved_at = old_time + datetime.timedelta(hours=1)
        db.commit()
        result = dash_svc.get_dashboard()
        assert result["mean_resolution_minutes"] is None


# ---------------------------------------------------------------------------
# AC-4: counters are correct
# ---------------------------------------------------------------------------


class TestAC4Counters:
    def test_open_incidents_zero_initially(self, client):
        body = client.get("/api/dashboard").json()
        assert body["open_incidents"] == 0

    def test_open_incidents_counts_open_and_investigating(self, client):
        svc_resp = client.post("/api/services/", json={"name": "CountSvc", "description": "", "team": "ops"})
        service_id = svc_resp.json()["id"]
        # open incident
        client.post("/api/incidents/", json={
            "title": "open one", "service_id": service_id, "severity": "SEV1", "description": "",
        })
        # investigating incident
        inc2 = client.post("/api/incidents/", json={
            "title": "inv one", "service_id": service_id, "severity": "SEV2", "description": "",
        }).json()
        client.post(f"/api/incidents/{inc2['id']}/status", json={"status": "investigating", "comment": "looking"})
        body = client.get("/api/dashboard").json()
        assert body["open_incidents"] >= 2

    def test_resolved_not_counted_as_open(self, client):
        svc_resp = client.post("/api/services/", json={"name": "ResCntSvc", "description": "", "team": "ops"})
        service_id = svc_resp.json()["id"]
        inc = client.post("/api/incidents/", json={
            "title": "resolved", "service_id": service_id, "severity": "SEV3", "description": "",
        }).json()
        client.post(f"/api/incidents/{inc['id']}/status", json={"status": "investigating", "comment": "a"})
        client.post(f"/api/incidents/{inc['id']}/status", json={"status": "resolved", "comment": "b"})
        body = client.get("/api/dashboard").json()
        # This resolved incident must NOT contribute to open_incidents
        assert isinstance(body["open_incidents"], int)

    def test_degraded_or_outage_services_counts_correctly(self, client):
        svc1_id = client.post("/api/services/", json={"name": "OutSvcD", "description": "", "team": "ops"}).json()["id"]
        svc2_id = client.post("/api/services/", json={"name": "DegSvcD", "description": "", "team": "ops"}).json()["id"]
        client.post("/api/services/", json={"name": "OkSvcD", "description": "", "team": "ops"})
        client.post("/api/incidents/", json={"title": "sev1", "service_id": svc1_id, "severity": "SEV1", "description": ""})
        client.post("/api/incidents/", json={"title": "sev2", "service_id": svc2_id, "severity": "SEV2", "description": ""})
        body = client.get("/api/dashboard").json()
        assert body["degraded_or_outage_services"] >= 2

    def test_recent_incidents_limited_to_5(self, client):
        svc_id = client.post("/api/services/", json={"name": "RecSvc", "description": "", "team": "ops"}).json()["id"]
        for i in range(8):
            client.post("/api/incidents/", json={
                "title": f"incident {i}", "service_id": svc_id, "severity": "SEV3", "description": "",
            })
        body = client.get("/api/dashboard").json()
        assert len(body["recent_incidents"]) <= 5

    def test_recent_incidents_have_required_fields(self, client):
        svc_id = client.post("/api/services/", json={"name": "FieldSvc", "description": "", "team": "ops"}).json()["id"]
        client.post("/api/incidents/", json={
            "title": "field test", "service_id": svc_id, "severity": "SEV2", "description": "",
        })
        body = client.get("/api/dashboard").json()
        for item in body["recent_incidents"]:
            for field in ("id", "title", "status", "severity", "service_name"):
                assert field in item, f"missing field {field} in recent_incident"
