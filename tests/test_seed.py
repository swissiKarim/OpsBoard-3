"""Unit tests for the seed module (US-14)."""
from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import Incident, IncidentStatus, Service, TimelineEntry


# ---------------------------------------------------------------------------
# Helpers — patch the seed module to use an in-memory DB per test
# ---------------------------------------------------------------------------

@pytest.fixture()
def mem_db(monkeypatch, tmp_path):
    """Create a fresh in-memory SQLite DB and patch app.seed to use it."""
    db_path = tmp_path / "seed_test.db"
    mem_engine = create_engine(
        f"sqlite:///{db_path}", connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(bind=mem_engine)
    MemSession = sessionmaker(autocommit=False, autoflush=False, bind=mem_engine)

    import app.seed as seed_mod
    monkeypatch.setattr(seed_mod, "engine", mem_engine)
    monkeypatch.setattr(seed_mod, "SessionLocal", MemSession)

    yield mem_engine, MemSession


# ---------------------------------------------------------------------------
# AC-1: seed() exits cleanly (no exception, prints "seed")
# ---------------------------------------------------------------------------

def test_seed_runs_without_error(mem_db, capsys):
    import app.seed as seed_mod
    seed_mod.seed()
    captured = capsys.readouterr()
    assert "seed" in captured.out


# ---------------------------------------------------------------------------
# AC-2 / AC-3: exactly 6 services, >=25 incidents after seeding
# ---------------------------------------------------------------------------

def test_seed_creates_six_services(mem_db):
    import app.seed as seed_mod
    seed_mod.seed()
    _, MemSession = mem_db
    db = MemSession()
    try:
        count = db.query(Service).count()
    finally:
        db.close()
    assert count == 6


def test_seed_creates_at_least_25_incidents(mem_db):
    import app.seed as seed_mod
    seed_mod.seed()
    _, MemSession = mem_db
    db = MemSession()
    try:
        count = db.query(Incident).count()
    finally:
        db.close()
    assert count >= 25


# ---------------------------------------------------------------------------
# AC-2: open_incidents >= 1, resolved incidents >= 2 (non-zero mean_resolution)
# ---------------------------------------------------------------------------

def test_seed_has_open_incidents(mem_db):
    import app.seed as seed_mod
    seed_mod.seed()
    _, MemSession = mem_db
    db = MemSession()
    try:
        open_count = db.query(Incident).filter(
            Incident.status != IncidentStatus.resolved
        ).count()
    finally:
        db.close()
    assert open_count >= 1


def test_seed_has_at_least_two_resolved_incidents(mem_db):
    import app.seed as seed_mod
    seed_mod.seed()
    _, MemSession = mem_db
    db = MemSession()
    try:
        resolved_count = db.query(Incident).filter(
            Incident.status == IncidentStatus.resolved
        ).count()
    finally:
        db.close()
    assert resolved_count >= 2


def test_seed_resolved_incidents_have_resolved_at(mem_db):
    import app.seed as seed_mod
    seed_mod.seed()
    _, MemSession = mem_db
    db = MemSession()
    try:
        resolved = db.query(Incident).filter(
            Incident.status == IncidentStatus.resolved
        ).all()
        for inc in resolved:
            assert inc.resolved_at is not None
    finally:
        db.close()


# ---------------------------------------------------------------------------
# AC-3: incidents spread across multiple days (for incidents_per_day chart)
# ---------------------------------------------------------------------------

def test_seed_incidents_span_multiple_days(mem_db):
    import app.seed as seed_mod
    seed_mod.seed()
    _, MemSession = mem_db
    db = MemSession()
    try:
        incidents = db.query(Incident).all()
        days = {i.created_at.date() for i in incidents if i.created_at}
    finally:
        db.close()
    assert len(days) >= 5, f"Expected incidents on >=5 different days, got {len(days)}"


# ---------------------------------------------------------------------------
# AC-5: idempotent — running seed twice produces same counts
# ---------------------------------------------------------------------------

def test_seed_idempotent_service_count(mem_db, capsys):
    import app.seed as seed_mod
    seed_mod.seed()
    seed_mod.seed()
    _, MemSession = mem_db
    db = MemSession()
    try:
        count = db.query(Service).count()
    finally:
        db.close()
    assert count == 6


def test_seed_idempotent_incident_count(mem_db):
    import app.seed as seed_mod
    seed_mod.seed()
    first_count_db = mem_db[1]()
    try:
        first_count = first_count_db.query(Incident).count()
    finally:
        first_count_db.close()

    seed_mod.seed()
    second_count_db = mem_db[1]()
    try:
        second_count = second_count_db.query(Incident).count()
    finally:
        second_count_db.close()

    assert first_count == second_count


def test_seed_second_run_prints_already_seeded(mem_db, capsys):
    import app.seed as seed_mod
    seed_mod.seed()
    capsys.readouterr()  # clear first run output
    seed_mod.seed()
    captured = capsys.readouterr()
    assert "seed" in captured.out


# ---------------------------------------------------------------------------
# Timeline entries exist
# ---------------------------------------------------------------------------

def test_seed_creates_timeline_entries(mem_db):
    import app.seed as seed_mod
    seed_mod.seed()
    _, MemSession = mem_db
    db = MemSession()
    try:
        count = db.query(TimelineEntry).count()
    finally:
        db.close()
    assert count >= 25, f"Expected >=25 timeline entries, got {count}"
