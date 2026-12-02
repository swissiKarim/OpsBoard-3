"""Demo seed command.

Usage:
    python -m app.seed

Populates the database with:
  - 6 Services with different names, teams and statuses
  - 25 Incidents spread across the last 30 days (SEV1–SEV3, open/investigating/resolved)
  - Timeline entries for each status transition
  - At least 1 SEV1 open incident (causes outage on one service)
  - At least 2 resolved incidents (non-zero mean_resolution_minutes on dashboard)

Idempotent: running twice does not create duplicates.  Service names are used
as the uniqueness key; if all seed services already exist the command exits 0
with a "already seeded" message.
"""
from __future__ import annotations

import datetime
import sys

from app.database import Base, SessionLocal, engine
from app.models import Incident, IncidentSeverity, IncidentStatus, Service, TimelineEntry

# ---------------------------------------------------------------------------
# Seed data definitions
# ---------------------------------------------------------------------------

SERVICES = [
    {
        "name": "API Gateway",
        "description": "Central entry point for all external API traffic",
        "team": "Platform",
    },
    {
        "name": "Auth Service",
        "description": "Authentication and authorisation microservice",
        "team": "Security",
    },
    {
        "name": "Payment Processor",
        "description": "Handles payment transactions and billing",
        "team": "Payments",
    },
    {
        "name": "Notification Service",
        "description": "Sends emails, SMS and push notifications",
        "team": "Growth",
    },
    {
        "name": "Data Pipeline",
        "description": "ETL and streaming data processing",
        "team": "Data",
    },
    {
        "name": "Frontend CDN",
        "description": "Static asset delivery and edge caching",
        "team": "Frontend",
    },
]

# Incident blueprint: (title, service_index, severity, status, days_ago_created, hours_to_resolve)
# days_ago_created: how many days before "now" the incident was created
# hours_to_resolve: hours after creation that it was resolved (None = not resolved)
INCIDENT_BLUEPRINTS: list[tuple[str, int, str, str, int, float | None]] = [
    # --- open SEV1 (causes outage on API Gateway) ---
    ("API Gateway connection timeouts",         0, "SEV1", "open",          1,  None),
    # --- open SEV1 on Payment Processor ---
    ("Payment transactions failing",            2, "SEV1", "open",          0,  None),
    # --- investigating ---
    ("Auth token refresh loop",                 1, "SEV2", "investigating", 2,  None),
    ("Notification emails delayed",             3, "SEV2", "investigating", 1,  None),
    ("Data Pipeline lag > 10 min",              4, "SEV3", "investigating", 3,  None),
    # --- resolved (spread across last 30 days) ---
    ("CDN cache invalidation failure",          5, "SEV2", "resolved",      29, 4.0),
    ("Auth service 503 errors",                 1, "SEV1", "resolved",      27, 2.5),
    ("Payment duplicate charges",               2, "SEV1", "resolved",      25, 6.0),
    ("API Gateway latency spike",               0, "SEV2", "resolved",      23, 3.0),
    ("Notification SMS delivery failure",       3, "SEV3", "resolved",      21, 1.5),
    ("Data Pipeline job crash",                 4, "SEV2", "resolved",      19, 5.0),
    ("Frontend CDN 404 surge",                  5, "SEV3", "resolved",      18, 2.0),
    ("Auth brute-force lockout storm",          1, "SEV2", "resolved",      16, 4.5),
    ("Payment reconciliation mismatch",         2, "SEV3", "resolved",      15, 3.5),
    ("API Gateway TLS cert near-expiry alert",  0, "SEV3", "resolved",      13, 1.0),
    ("Notification push token expiry",          3, "SEV2", "resolved",      12, 2.0),
    ("Data Pipeline schema migration lag",      4, "SEV3", "resolved",      11, 6.5),
    ("CDN origin pull failure",                 5, "SEV2", "resolved",      10, 3.0),
    ("Auth LDAP sync timeout",                  1, "SEV3", "resolved",       9, 1.5),
    ("Payment gateway SSL error",               2, "SEV2", "resolved",       8, 4.0),
    ("API Gateway rate-limit misconfiguration", 0, "SEV3", "resolved",       7, 2.5),
    ("Notification queue backlog",              3, "SEV1", "resolved",       6, 5.0),
    ("Data Pipeline memory OOM",               4, "SEV2", "resolved",       5, 3.0),
    ("CDN DDoS mitigation trigger",             5, "SEV1", "resolved",       4, 7.0),
    ("Auth service cold-start delay",           1, "SEV3", "resolved",       2, 1.0),
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _ago(days: int = 0, hours: float = 0) -> datetime.datetime:
    """Return a UTC datetime N days and H hours in the past."""
    return datetime.datetime.utcnow() - datetime.timedelta(days=days, hours=hours)


def _get_or_create_service(db, name: str, description: str, team: str) -> tuple[Service, bool]:
    """Return (service, created). created=True if a new row was inserted."""
    svc = db.query(Service).filter(Service.name == name).first()
    if svc is not None:
        return svc, False
    svc = Service(name=name, description=description, team=team)
    db.add(svc)
    db.flush()
    return svc, True


def _incident_exists(db, title: str, service_id: int) -> bool:
    return (
        db.query(Incident)
        .filter(Incident.title == title, Incident.service_id == service_id)
        .first()
    ) is not None


def _add_timeline(
    db,
    incident: Incident,
    from_status: IncidentStatus,
    to_status: IncidentStatus,
    comment: str,
    when: datetime.datetime,
) -> None:
    entry = TimelineEntry(
        incident_id=incident.id,
        actor="OPSBOARD_SEED",
        comment=comment,
        from_status=from_status,
        to_status=to_status,
        timestamp=when,
    )
    db.add(entry)


# ---------------------------------------------------------------------------
# Main seed function
# ---------------------------------------------------------------------------

def seed() -> None:
    """Run the seed; idempotent."""
    # Ensure tables exist (safe to call multiple times)
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        # ---- Services ----
        services_created = 0
        service_objs: list[Service] = []
        for s in SERVICES:
            svc, created = _get_or_create_service(db, s["name"], s["description"], s["team"])
            service_objs.append(svc)
            if created:
                services_created += 1
        db.flush()

        # ---- Incidents ----
        incidents_created = 0
        for title, svc_idx, severity_str, status_str, days_ago, hours_to_resolve in INCIDENT_BLUEPRINTS:
            svc = service_objs[svc_idx]
            if _incident_exists(db, title, svc.id):
                continue

            created_at = _ago(days=days_ago)
            severity = IncidentSeverity(severity_str)
            status = IncidentStatus(status_str)

            # resolved_at and updated_at depend on status
            if status == IncidentStatus.resolved and hours_to_resolve is not None:
                resolved_at = created_at + datetime.timedelta(hours=hours_to_resolve)
                updated_at = resolved_at
            else:
                resolved_at = None
                updated_at = created_at + datetime.timedelta(minutes=30)

            inc = Incident(
                title=title,
                description=f"[SEED] {title}",
                severity=severity,
                status=status,
                service_id=svc.id,
                created_at=created_at,
                updated_at=updated_at,
                resolved_at=resolved_at,
            )
            db.add(inc)
            db.flush()

            # Timeline: "created" entry
            _add_timeline(
                db, inc,
                from_status=IncidentStatus.open,
                to_status=IncidentStatus.open,
                comment="Incident created by seed",
                when=created_at,
            )

            # Additional timeline entries based on final status
            if status in (IncidentStatus.investigating, IncidentStatus.resolved):
                investigating_at = created_at + datetime.timedelta(minutes=15)
                _add_timeline(
                    db, inc,
                    from_status=IncidentStatus.open,
                    to_status=IncidentStatus.investigating,
                    comment="Investigation started",
                    when=investigating_at,
                )

            if status == IncidentStatus.resolved and resolved_at is not None:
                _add_timeline(
                    db, inc,
                    from_status=IncidentStatus.investigating,
                    to_status=IncidentStatus.resolved,
                    comment="Issue resolved and verified",
                    when=resolved_at,
                )

            incidents_created += 1

        db.commit()

        # ---- Summary ----
        total_services = db.query(Service).count()
        total_incidents = db.query(Incident).count()
        total_resolved = db.query(Incident).filter(
            Incident.status == IncidentStatus.resolved
        ).count()
        total_open = db.query(Incident).filter(
            Incident.status != IncidentStatus.resolved
        ).count()

        if services_created == 0 and incidents_created == 0:
            print(
                "seed: already seeded — no new data created "
                f"(services={total_services}, incidents={total_incidents})"
            )
        else:
            print(
                f"seed: done — "
                f"services_created={services_created} (total={total_services}), "
                f"incidents_created={incidents_created} (total={total_incidents}), "
                f"open={total_open}, resolved={total_resolved}"
            )

    finally:
        db.close()


if __name__ == "__main__":
    seed()
    sys.exit(0)
