import datetime

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app import models  # noqa: F401 — registers all models with Base
from app.database import Base, SessionLocal, engine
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
            .limit(8)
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
def services_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="stub.html",
        context={"active_nav": "services", "page_name": "Services"},
    )


@app.get("/incidents", response_class=HTMLResponse, tags=["ui"], include_in_schema=False)
def incidents_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="stub.html",
        context={"active_nav": "incidents", "page_name": "Incidents"},
    )
