"""REST API endpoint for the dashboard."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.dashboard_service import DashboardService

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("", summary="Dashboard KPIs")
def get_dashboard(db: Session = Depends(get_db)) -> dict[str, Any]:
    """Return all dashboard KPIs in a single call.

    - **open_incidents**: count of incidents with status open or investigating
    - **degraded_or_outage_services**: count of services with derived status degraded or outage
    - **mean_resolution_minutes**: avg resolution duration in minutes for incidents resolved
      in the last 30 days; `null` if none
    - **incidents_per_day**: array of `{date, count}` for the last 14 days
    - **recent_incidents**: last 5 incidents ordered by `updated_at` descending
    """
    return DashboardService(db).get_dashboard()
