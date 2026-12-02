from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app import models  # noqa: F401 — registers all models with Base
from app.database import Base, engine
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


@app.get("/health", tags=["ops"])
def health_check():
    """Health endpoint — always returns HTTP 200."""
    return {"status": "ok"}
