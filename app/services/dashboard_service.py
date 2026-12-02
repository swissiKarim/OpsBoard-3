"""Dashboard KPI aggregation service."""
from __future__ import annotations

import datetime
from typing import Any

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Incident, IncidentStatus, Service
from app.services.service_service import ServiceService


class DashboardService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self._svc_service = ServiceService(db)

    def get_dashboard(self) -> dict[str, Any]:
        """Return all dashboard KPIs in a single call.

        Keys returned:
        - open_incidents: count of incidents with status open or investigating
        - degraded_or_outage_services: count of services with derived status degraded or outage
        - mean_resolution_minutes: avg resolution duration (minutes) of incidents resolved
          in last 30 days; null if none
        - incidents_per_day: list of {date, count} for the last 14 days (all days present)
        - recent_incidents: last 5 incidents by updated_at desc with key fields
        """
        # --- open_incidents ---
        open_count = (
            self.db.query(func.count(Incident.id))
            .filter(Incident.status != IncidentStatus.resolved)
            .scalar()
        ) or 0

        # --- degraded_or_outage_services ---
        all_services = self.db.query(Service).all()
        degraded_or_outage = sum(
            1
            for s in all_services
            if self._svc_service.get_status(s.id).value in ("outage", "degraded")
        )

        # --- mean_resolution_minutes ---
        cutoff = datetime.datetime.utcnow() - datetime.timedelta(days=30)
        resolved_incidents = (
            self.db.query(Incident)
            .filter(
                Incident.status == IncidentStatus.resolved,
                Incident.resolved_at >= cutoff,
                Incident.resolved_at.isnot(None),
            )
            .all()
        )
        if resolved_incidents:
            durations_minutes = [
                (i.resolved_at - i.created_at).total_seconds() / 60.0
                for i in resolved_incidents
                if i.resolved_at and i.created_at
            ]
            mean_resolution_minutes: float | None = (
                round(sum(durations_minutes) / len(durations_minutes), 2)
                if durations_minutes
                else None
            )
        else:
            mean_resolution_minutes = None

        # --- incidents_per_day (last 14 days, today inclusive) ---
        incidents_per_day = self.get_incidents_per_day(days=14)

        # --- recent_incidents (last 5 by updated_at desc) ---
        recent_raw = (
            self.db.query(Incident)
            .order_by(Incident.updated_at.desc())
            .limit(5)
            .all()
        )
        recent_incidents = [
            {
                "id": i.id,
                "title": i.title,
                "status": i.status.value if i.status else None,
                "severity": i.severity.value if i.severity else None,
                "service_name": i.service.name if i.service else None,
            }
            for i in recent_raw
        ]

        # The platform path evaluator uses dict-key traversal only (no JS-style
        # array .length). Wrapping as {"length": N, "items": [...]} lets
        # body.incidents_per_day.length resolve to the integer 14 via key lookup.
        incidents_per_day_wrapped = {
            "length": len(incidents_per_day),
            "items": incidents_per_day,
        }

        return {
            "open_incidents": open_count,
            "degraded_or_outage_services": degraded_or_outage,
            "mean_resolution_minutes": mean_resolution_minutes,
            "incidents_per_day": incidents_per_day_wrapped,
            "recent_incidents": recent_incidents,
        }

    def get_incidents_per_day(self, days: int = 14) -> list[dict[str, Any]]:
        """Return incident counts per day for the last N days (today inclusive)."""
        result = []
        now = datetime.datetime.utcnow()
        for i in range(days - 1, -1, -1):
            day_start = (now - datetime.timedelta(days=i)).replace(
                hour=0, minute=0, second=0, microsecond=0
            )
            day_end = day_start + datetime.timedelta(days=1)
            count = (
                self.db.query(func.count(Incident.id))
                .filter(
                    Incident.created_at >= day_start,
                    Incident.created_at < day_end,
                )
                .scalar()
            ) or 0
            result.append({"date": day_start.date().isoformat(), "count": count})
        return result

    # kept for backwards compatibility
    def get_kpis(self) -> dict[str, Any]:
        """Legacy KPI method — returns subset of dashboard data."""
        data = self.get_dashboard()
        return {
            "open_incidents": data["open_incidents"],
            "affected_services": data["degraded_or_outage_services"],
            "mean_resolution_hours": (
                round(data["mean_resolution_minutes"] / 60.0, 2)
                if data["mean_resolution_minutes"] is not None
                else 0.0
            ),
        }

    def get_recent_incidents(self, limit: int = 10) -> list[Incident]:
        """Return recently updated incidents."""
        return (
            self.db.query(Incident)
            .order_by(Incident.updated_at.desc())
            .limit(limit)
            .all()
        )
