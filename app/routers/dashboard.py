"""REST API endpoint for Dashboard KPIs."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.dashboard_service import DashboardService

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/")
def get_dashboard(db: Session = Depends(get_db)) -> dict[str, Any]:
    """Return dashboard KPIs and incidents-per-day chart data."""
    svc = DashboardService(db)
    kpis = svc.get_kpis()
    incidents_per_day = svc.get_incidents_per_day(days=14)
    recent = svc.get_recent_incidents(limit=10)

    # Normalise field names to match PO scenario expectations:
    # open_incidents, degraded_or_outage_services, mean_resolution_minutes
    return {
        "open_incidents": kpis["open_incidents"],
        "degraded_or_outage_services": kpis["affected_services"],
        "mean_resolution_minutes": round(kpis["mean_resolution_hours"] * 60, 2),
        "incidents_per_day": incidents_per_day,
        "recent_incidents": [
            {
                "id": i.id,
                "title": i.title,
                "status": i.status.value if i.status else None,
                "severity": i.severity.value if i.severity else None,
                "updated_at": i.updated_at.isoformat() if i.updated_at else None,
            }
            for i in recent
        ],
    }
