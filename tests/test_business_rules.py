"""Unit tests for BR-01 through BR-04 (US-02 AC-6)."""
from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import IncidentSeverity, IncidentStatus, ServiceStatus
from app.services.incident_service import ACTOR, IncidentService, InvalidTransitionError
from app.services.service_service import ServiceService


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def db():
    """In-memory SQLite session per test."""
    engine = create_engine(
        "sqlite:///:memory:", connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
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
def service(svc_svc):
    return svc_svc.create(name="TestService", description="desc", team="ops")


# ---------------------------------------------------------------------------
# BR-01: status derivation
# ---------------------------------------------------------------------------


class TestBR01StatusDerivation:
    def test_no_incidents_is_operational(self, svc_svc, service):
        assert svc_svc.get_status(service.id) == ServiceStatus.operational

    def test_sev1_open_incident_causes_outage(self, svc_svc, inc_svc, service):
        inc_svc.create("SEV1 issue", service.id, IncidentSeverity.SEV1)
        assert svc_svc.get_status(service.id) == ServiceStatus.outage

    def test_sev2_open_incident_causes_degraded(self, svc_svc, inc_svc, service):
        inc_svc.create("SEV2 issue", service.id, IncidentSeverity.SEV2)
        assert svc_svc.get_status(service.id) == ServiceStatus.degraded

    def test_sev3_open_incident_causes_degraded(self, svc_svc, inc_svc, service):
        inc_svc.create("SEV3 issue", service.id, IncidentSeverity.SEV3)
        assert svc_svc.get_status(service.id) == ServiceStatus.degraded

    def test_sev1_takes_priority_over_sev2(self, svc_svc, inc_svc, service):
        inc_svc.create("SEV1 issue", service.id, IncidentSeverity.SEV1)
        inc_svc.create("SEV2 issue", service.id, IncidentSeverity.SEV2)
        assert svc_svc.get_status(service.id) == ServiceStatus.outage

    def test_resolved_sev1_does_not_cause_outage(self, svc_svc, inc_svc, service):
        incident = inc_svc.create("SEV1 issue", service.id, IncidentSeverity.SEV1)
        inc_svc.change_status(incident.id, IncidentStatus.investigating, comment="looking")
        inc_svc.change_status(incident.id, IncidentStatus.resolved, comment="fixed")
        assert svc_svc.get_status(service.id) == ServiceStatus.operational

    def test_investigating_sev1_still_causes_outage(self, svc_svc, inc_svc, service):
        incident = inc_svc.create("SEV1 issue", service.id, IncidentSeverity.SEV1)
        inc_svc.change_status(incident.id, IncidentStatus.investigating, comment="looking")
        assert svc_svc.get_status(service.id) == ServiceStatus.outage


# ---------------------------------------------------------------------------
# BR-02 / BR-03: state machine transitions
# ---------------------------------------------------------------------------


class TestBR02BR03StateMachine:
    def test_open_to_investigating_valid(self, inc_svc, service):
        incident = inc_svc.create("issue", service.id, IncidentSeverity.SEV2)
        result = inc_svc.change_status(incident.id, IncidentStatus.investigating, comment="checking")
        assert result.status == IncidentStatus.investigating

    def test_investigating_to_resolved_valid(self, inc_svc, service):
        incident = inc_svc.create("issue", service.id, IncidentSeverity.SEV2)
        inc_svc.change_status(incident.id, IncidentStatus.investigating, comment="checking")
        result = inc_svc.change_status(incident.id, IncidentStatus.resolved, comment="done")
        assert result.status == IncidentStatus.resolved

    def test_open_to_resolved_invalid(self, inc_svc, service):
        incident = inc_svc.create("issue", service.id, IncidentSeverity.SEV1)
        with pytest.raises(InvalidTransitionError):
            inc_svc.change_status(incident.id, IncidentStatus.resolved, comment="skip")

    def test_resolved_to_open_invalid(self, inc_svc, service):
        incident = inc_svc.create("issue", service.id, IncidentSeverity.SEV1)
        inc_svc.change_status(incident.id, IncidentStatus.investigating, comment="checking")
        inc_svc.change_status(incident.id, IncidentStatus.resolved, comment="done")
        with pytest.raises(InvalidTransitionError):
            inc_svc.change_status(incident.id, IncidentStatus.open, comment="reopen")

    def test_resolved_to_investigating_invalid(self, inc_svc, service):
        incident = inc_svc.create("issue", service.id, IncidentSeverity.SEV3)
        inc_svc.change_status(incident.id, IncidentStatus.investigating, comment="checking")
        inc_svc.change_status(incident.id, IncidentStatus.resolved, comment="done")
        with pytest.raises(InvalidTransitionError):
            inc_svc.change_status(incident.id, IncidentStatus.investigating, comment="reopen")

    def test_investigating_to_open_invalid(self, inc_svc, service):
        incident = inc_svc.create("issue", service.id, IncidentSeverity.SEV2)
        inc_svc.change_status(incident.id, IncidentStatus.investigating, comment="checking")
        with pytest.raises(InvalidTransitionError):
            inc_svc.change_status(incident.id, IncidentStatus.open, comment="back")


# ---------------------------------------------------------------------------
# BR-04: timeline entry on every status change
# ---------------------------------------------------------------------------


class TestBR04Timeline:
    def test_status_change_creates_timeline_entry(self, inc_svc, db, service):
        incident = inc_svc.create("issue", service.id, IncidentSeverity.SEV2)
        # creation adds one entry; now change status
        initial_count = len(incident.timeline)
        inc_svc.change_status(incident.id, IncidentStatus.investigating, comment="checking now")
        db.refresh(incident)
        assert len(incident.timeline) == initial_count + 1

    def test_timeline_entry_has_actor(self, inc_svc, db, service):
        incident = inc_svc.create("issue", service.id, IncidentSeverity.SEV2)
        inc_svc.change_status(incident.id, IncidentStatus.investigating, comment="checking now")
        db.refresh(incident)
        # Find the investigating entry
        entry = next(e for e in incident.timeline if e.to_status == IncidentStatus.investigating)
        assert entry.actor == ACTOR

    def test_timeline_entry_has_timestamp(self, inc_svc, db, service):
        incident = inc_svc.create("issue", service.id, IncidentSeverity.SEV2)
        inc_svc.change_status(incident.id, IncidentStatus.investigating, comment="checking now")
        db.refresh(incident)
        entry = next(e for e in incident.timeline if e.to_status == IncidentStatus.investigating)
        assert entry.timestamp is not None

    def test_timeline_entry_has_comment(self, inc_svc, db, service):
        incident = inc_svc.create("issue", service.id, IncidentSeverity.SEV2)
        inc_svc.change_status(incident.id, IncidentStatus.investigating, comment="checking now")
        db.refresh(incident)
        entry = next(e for e in incident.timeline if e.to_status == IncidentStatus.investigating)
        assert entry.comment == "checking now"

    def test_timeline_entry_has_from_and_to_status(self, inc_svc, db, service):
        incident = inc_svc.create("issue", service.id, IncidentSeverity.SEV2)
        inc_svc.change_status(incident.id, IncidentStatus.investigating, comment="checking")
        db.refresh(incident)
        entry = next(e for e in incident.timeline if e.to_status == IncidentStatus.investigating)
        assert entry.from_status == IncidentStatus.open
        assert entry.to_status == IncidentStatus.investigating

    def test_every_transition_adds_entry(self, inc_svc, db, service):
        incident = inc_svc.create("issue", service.id, IncidentSeverity.SEV1)
        # create: 1 entry
        inc_svc.change_status(incident.id, IncidentStatus.investigating, comment="a")
        inc_svc.change_status(incident.id, IncidentStatus.resolved, comment="b")
        db.refresh(incident)
        # 1 (create) + 2 (transitions) = 3
        assert len(incident.timeline) == 3


# ---------------------------------------------------------------------------
# BR-05: pagination
# ---------------------------------------------------------------------------


class TestBR05Pagination:
    def test_list_returns_at_most_20(self, inc_svc, svc_svc, db):
        svc = svc_svc.create(name="PaginationSvc")
        for i in range(25):
            inc_svc.create(f"incident {i}", svc.id, IncidentSeverity.SEV3)
        result = inc_svc.list(page=1)
        assert len(result["items"]) <= 20

    def test_list_page2_has_remaining(self, inc_svc, svc_svc, db):
        svc = svc_svc.create(name="PaginationSvc2")
        for i in range(25):
            inc_svc.create(f"incident {i}", svc.id, IncidentSeverity.SEV3)
        result = inc_svc.list(page=2, service_id=svc.id)
        assert len(result["items"]) == 5

    def test_service_list_returns_at_most_20(self, svc_svc, db):
        for i in range(25):
            svc_svc.create(name=f"Service {i}")
        result = svc_svc.list(page=1)
        assert len(result["items"]) <= 20
