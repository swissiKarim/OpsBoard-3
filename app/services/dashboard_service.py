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

    def get_kpis(self) -> dict[str, Any]:
        """Return dashboard KPIs:
        - open_incidents: count of non-resolved incidents
        - affected_services: count of services with degraded or outage status
        - mean_resolution_hours: mean resolution duration (hours) over last 30 days
        """
        open_count = (
            self.db.query(func.count(Incident.id))
            .filter(Incident.status != IncidentStatus.resolved)
            .scalar()
        ) or 0

        # Affected services = services with degraded or outage derived status
        all_services = self.db.query(Service).all()
        affected_services = sum(
            1
            for s in all_services
            if self._svc_service.get_status(s.id).value in ("outage", "degraded")
        )

        # Mean resolution duration over last 30 days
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
            durations = [
                (i.resolved_at - i.created_at).total_seconds() / 3600
                for i in resolved_incidents
                if i.resolved_at and i.created_at
            ]
            mean_resolution_hours = sum(durations) / len(durations) if durations else 0.0
        else:
            mean_resolution_hours = 0.0

        return {
            "open_incidents": open_count,
            "affected_services": affected_services,
            "mean_resolution_hours": round(mean_resolution_hours, 2),
        }

    def get_incidents_per_day(self, days: int = 14) -> list[dict[str, Any]]:
        """Return incident counts per day for the last N days."""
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

    def get_recent_incidents(self, limit: int = 10) -> list[Incident]:
        """Return recently updated incidents."""
        return (
            self.db.query(Incident)
            .order_by(Incident.updated_at.desc())
            .limit(limit)
            .all()
        )
