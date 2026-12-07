import datetime

from fastapi import Depends, FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app import models  # noqa: F401 — registers all models with Base
from app.database import Base, SessionLocal, engine, get_db
from app.routers import dashboard, incidents, services

# Create all tables at startup
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="OpsBoard",
    description="Incident & Service Dashboard",
    version="0.1.0",
)

# Mount static files
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# Register API routers
app.include_router(dashboard.router)
app.include_router(services.router)
app.include_router(incidents.router)

# Jinja2 templates
templates = Jinja2Templates(directory="app/templates")


# ---------------------------------------------------------------------------
# Dependency
# ---------------------------------------------------------------------------

def get_db_session() -> Session:
    db = SessionLocal()
    try:
        return db
    finally:
        pass  # caller must close


# ---------------------------------------------------------------------------
# View helpers
# ---------------------------------------------------------------------------

class _IncidentView:
    """Lightweight wrapper around an Incident ORM object that adds service_name."""

    def __init__(self, incident: "models.Incident", service_name: str) -> None:
        self._inc = incident
        self.service_name = service_name

    def __getattr__(self, name: str):
        return getattr(self._inc, name)


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------

@app.get("/health", tags=["ops"])
def health_check():
    """Health endpoint — always returns HTTP 200."""
    return {"status": "ok"}


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

def _build_chart_data(db: Session):
    """Return 14-day incident count list for the bar chart."""
    today = datetime.date.today()
    chart_data = []
    for offset in range(13, -1, -1):
        day = today - datetime.timedelta(days=offset)
        day_start = datetime.datetime(day.year, day.month, day.day, 0, 0, 0)
        day_end = datetime.datetime(day.year, day.month, day.day, 23, 59, 59)
        count = (
            db.query(models.Incident)
            .filter(
                models.Incident.created_at >= day_start,
                models.Incident.created_at <= day_end,
            )
            .count()
        )
        chart_data.append(
            {
                "label": day.strftime("%b %d"),
                "short_label": day.strftime("%d"),
                "count": count,
            }
        )
    return chart_data


def _mean_resolution_hours(db: Session):
    """Mean resolution time (hours) for incidents resolved in last 30 days."""
    cutoff = (
        datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
        - datetime.timedelta(days=30)
    )
    resolved = (
        db.query(models.Incident)
        .filter(
            models.Incident.status == models.IncidentStatus.resolved,
            models.Incident.resolved_at.isnot(None),
            models.Incident.resolved_at >= cutoff,
        )
        .all()
    )
    if not resolved:
        return None
    total_hours = sum(
        (inc.resolved_at - inc.created_at).total_seconds() / 3600
        for inc in resolved
        if inc.resolved_at and inc.created_at
    )
    return total_hours / len(resolved)


@app.get("/", response_class=HTMLResponse, tags=["ui"])
def dashboard(request: Request):
    """Main dashboard page."""
    db = SessionLocal()
    try:
        open_incidents = (
            db.query(models.Incident)
            .filter(models.Incident.status != models.IncidentStatus.resolved)
            .count()
        )

        degraded_services = (
            db.query(models.Service)
            .filter(
                models.Service.status.in_(
                    [models.ServiceStatus.degraded, models.ServiceStatus.outage]
                )
            )
            .count()
        )

        mean_resolution_hours = _mean_resolution_hours(db)

        chart_data = _build_chart_data(db)

        recent_incidents = (
            db.query(models.Incident)
            .order_by(models.Incident.updated_at.desc())
            .limit(5)
            .all()
        )

        return templates.TemplateResponse(
            request=request,
            name="dashboard.html",
            context={
                "active_nav": "dashboard",
                "open_incidents": open_incidents,
                "degraded_services": degraded_services,
                "mean_resolution_hours": mean_resolution_hours,
                "chart_data": chart_data,
                "recent_incidents": recent_incidents,
            },
        )
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Stub routes for sidebar links (so nav hrefs resolve unless routers cover them)
# ---------------------------------------------------------------------------

@app.get("/services", response_class=HTMLResponse, tags=["ui"], include_in_schema=False)
def services_page(
    request: Request,
    page: int = 1,
    search: str = "",
    status: str = "",
):
    """Services list page with search, status filter and pagination."""
    db = SessionLocal()
    try:
        from app.services.service_service import ServiceService as _SvcSvc
        svc_svc = _SvcSvc(db)

        PAGE_SIZE = 20
        q = db.query(models.Service)

        if search:
            like = f"%{search}%"
            q = q.filter(
                models.Service.name.ilike(like)
                | models.Service.description.ilike(like)
                | models.Service.team.ilike(like)
            )

        all_svcs = q.all()

        # Derive status for each service, then filter
        def _svc_dict(svc):
            return {
                "id": svc.id,
                "name": svc.name,
                "description": svc.description,
                "team": svc.team,
                "status": svc_svc.get_status(svc.id).value,
            }

        all_dicts = [_svc_dict(s) for s in all_svcs]

        if status:
            all_dicts = [s for s in all_dicts if s["status"] == status]

        total = len(all_dicts)
        total_pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
        page = max(1, min(page, total_pages))
        start = (page - 1) * PAGE_SIZE
        services_page_items = all_dicts[start : start + PAGE_SIZE]

        return templates.TemplateResponse(
            request=request,
            name="services.html",
            context={
                "active_nav": "services",
                "services": services_page_items,
                "page": page,
                "total": total,
                "total_pages": total_pages,
                "search": search,
                "status_filter": status,
            },
        )
    finally:
        db.close()


@app.get("/incidents", response_class=HTMLResponse, tags=["ui"], include_in_schema=False)
def incidents_page(
    request: Request,
    page: int = 1,
    status: str | None = None,
    severity: str | None = None,
    service_id: int | None = None,
    search: str | None = None,
    sort: str | None = None,
    db: Session = Depends(get_db),
):
    """Incidents list page with search, filter, sort and pagination."""
    from app.models import IncidentSeverity, IncidentStatus
    from app.services.incident_service import PAGE_SIZE

    # Build query
    q = db.query(models.Incident)

    # Filters
    if search:
        term = f"%{search}%"
        q = q.filter(
            (models.Incident.title.ilike(term))
            | (models.Incident.description.ilike(term))
        )
    if status:
        try:
            q = q.filter(models.Incident.status == IncidentStatus(status))
        except ValueError:
            pass
    if severity:
        try:
            q = q.filter(models.Incident.severity == IncidentSeverity(severity))
        except ValueError:
            pass
    if service_id:
        q = q.filter(models.Incident.service_id == service_id)

    total = q.count()

    # Sorting
    sort_map = {
        "updated_desc": models.Incident.updated_at.desc(),
        "updated_asc": models.Incident.updated_at.asc(),
        "severity_asc": models.Incident.severity.asc(),
        "severity_desc": models.Incident.severity.desc(),
        "status_asc": models.Incident.status.asc(),
    }
    order = sort_map.get(sort or "updated_desc", models.Incident.updated_at.desc())
    q = q.order_by(order)

    # Pagination
    total_pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
    page = max(1, min(page, total_pages))
    incidents_raw = q.offset((page - 1) * PAGE_SIZE).limit(PAGE_SIZE).all()

    # Build list of dicts with service_name attached (avoids mutating ORM objects)
    service_map = {svc.id: svc.name for svc in db.query(models.Service).all()}
    incidents_with_names = []
    for inc in incidents_raw:
        incidents_with_names.append(_IncidentView(inc, service_map.get(inc.service_id, "Unknown")))

    # All services for filter dropdown
    all_services = db.query(models.Service).order_by(models.Service.name).all()

    return templates.TemplateResponse(
        request=request,
        name="incidents.html",
        context={
            "active_nav": "incidents",
            "incidents": incidents_with_names,
            "total": total,
            "page": page,
            "total_pages": total_pages,
            "search": search or "",
            "status": status or "",
            "severity": severity or "",
            "service_id": service_id,
            "sort": sort or "updated_desc",
            "services": all_services,
        },
    )
