import datetime

from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from urllib.parse import quote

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
def incidents_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="stub.html",
        context={"active_nav": "incidents", "page_name": "Incidents"},
    )


# ---------------------------------------------------------------------------
# Incident detail page  (US-12)
# ---------------------------------------------------------------------------

# Maps current status → next valid status (open→investigating→resolved)
_NEXT_STATUS = {
    models.IncidentStatus.open: "investigating",
    models.IncidentStatus.investigating: "resolved",
}


@app.get("/incidents/{incident_id}", response_class=HTMLResponse, tags=["ui"], include_in_schema=False)
def incident_detail_page(
    request: Request,
    incident_id: int,
    error: str = "",
    comment: str = "",
    db: Session = Depends(get_db),
):
    """Render the incident detail page with timeline and status-transition form."""
    from app.services.incident_service import IncidentService
    from app.services.service_service import ServiceService

    inc_svc = IncidentService(db)
    svc_svc = ServiceService(db)

    incident = inc_svc.get(incident_id)
    service = svc_svc.get(incident.service_id)
    service_status = svc_svc.get_status(service.id).value

    def _fmt(dt):
        if dt is None:
            return "—"
        return dt.strftime("%Y-%m-%d %H:%M UTC")

    inc_dict = {
        "id": incident.id,
        "title": incident.title,
        "description": incident.description,
        "severity": incident.severity.value,
        "status": incident.status.value,
        "service_id": incident.service_id,
        "created_at": _fmt(incident.created_at),
        "updated_at": _fmt(incident.updated_at),
    }

    timeline = [
        {
            "id": e.id,
            "actor": e.actor,
            "comment": e.comment,
            "timestamp": _fmt(e.timestamp),
            "from_status": e.from_status.value if e.from_status else None,
            "to_status": e.to_status.value if e.to_status else None,
        }
        for e in incident.timeline
    ]

    next_status = _NEXT_STATUS.get(incident.status, None)

    return templates.TemplateResponse(
        request=request,
        name="incident_detail.html",
        context={
            "active_nav": "incidents",
            "incident": inc_dict,
            "service": {"id": service.id, "name": service.name},
            "service_status": service_status,
            "timeline": timeline,
            "next_status": next_status,
            "error": error,
            "submitted_comment": comment,
        },
    )


def _render_detail_with_error(
    request: Request,
    incident_id: int,
    error: str,
    submitted_comment: str,
    db: Session,
) -> HTMLResponse:
    """Helper: re-render the incident detail page with an inline error."""
    from app.services.incident_service import IncidentService
    from app.services.service_service import ServiceService

    inc_svc = IncidentService(db)
    svc_svc = ServiceService(db)

    incident = inc_svc.get(incident_id)
    service = svc_svc.get(incident.service_id)
    service_status = svc_svc.get_status(service.id).value

    def _fmt(dt):
        if dt is None:
            return "—"
        return dt.strftime("%Y-%m-%d %H:%M UTC")

    inc_dict = {
        "id": incident.id,
        "title": incident.title,
        "description": incident.description,
        "severity": incident.severity.value,
        "status": incident.status.value,
        "service_id": incident.service_id,
        "created_at": _fmt(incident.created_at),
        "updated_at": _fmt(incident.updated_at),
    }

    timeline = [
        {
            "id": e.id,
            "actor": e.actor,
            "comment": e.comment,
            "timestamp": _fmt(e.timestamp),
            "from_status": e.from_status.value if e.from_status else None,
            "to_status": e.to_status.value if e.to_status else None,
        }
        for e in incident.timeline
    ]

    next_status = _NEXT_STATUS.get(incident.status, None)

    return templates.TemplateResponse(
        request=request,
        name="incident_detail.html",
        context={
            "active_nav": "incidents",
            "incident": inc_dict,
            "service": {"id": service.id, "name": service.name},
            "service_status": service_status,
            "timeline": timeline,
            "next_status": next_status,
            "error": error,
            "submitted_comment": submitted_comment,
        },
        status_code=422,
    )


@app.post("/incidents/{incident_id}/transition", response_class=HTMLResponse, tags=["ui"], include_in_schema=False)
def incident_transition(
    request: Request,
    incident_id: int,
    comment: str = Form(default=""),
    to_status: str = Form(default=""),
    db: Session = Depends(get_db),
):
    """Handle status-transition form submission (US-12)."""
    # Validate comment is provided
    if not comment or not comment.strip():
        return _render_detail_with_error(
            request=request,
            incident_id=incident_id,
            error="A comment is required to advance the status.",
            submitted_comment=comment,
            db=db,
        )

    # Perform the transition
    from app.services.incident_service import IncidentService, InvalidTransitionError

    inc_svc = IncidentService(db)
    try:
        inc_svc.change_status(
            incident_id=incident_id,
            to_status=to_status,
            comment=comment.strip(),
        )
    except InvalidTransitionError as exc:
        return RedirectResponse(
            url=f"/incidents/{incident_id}?error={quote(str(exc))}",
            status_code=303,
        )

    toast_msg = quote(f"Status advanced to {to_status}.")
    return RedirectResponse(
        url=f"/incidents/{incident_id}?toast={toast_msg}",
        status_code=303,
    )
