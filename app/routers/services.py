"""REST API endpoints for Services."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, field_validator
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Service as _Service, ServiceStatus
from app.services.service_service import ServiceService

router = APIRouter(prefix="/api/services", tags=["services"])


class ServiceCreate(BaseModel):
    name: str
    description: str = ""
    team: str = ""

    @field_validator("name")
    @classmethod
    def name_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("name must not be empty")
        return v


class ServiceUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    team: str | None = None


@router.post("/", status_code=201)
def create_service(payload: ServiceCreate, db: Session = Depends(get_db)) -> dict[str, Any]:
    svc_svc = ServiceService(db)
    svc = svc_svc.create(
        name=payload.name,
        description=payload.description,
        team=payload.team,
    )
    return svc_svc.to_dict(svc)


@router.get("/")
def list_services(
    page: int = 1,
    search: str | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    svc_svc = ServiceService(db)
    # Fetch all (search handled in Python so derived status is available)
    q = db.query(_Service)
    if search:
        like = f"%{search}%"
        q = q.filter(
            _Service.name.ilike(like)
            | _Service.description.ilike(like)
            | _Service.team.ilike(like)
        )
    all_svcs = q.all()
    all_dicts = [svc_svc.to_dict(s) for s in all_svcs]
    if status:
        all_dicts = [s for s in all_dicts if s["status"] == status]
    page_size = 20
    total = len(all_dicts)
    start = (page - 1) * page_size
    items = all_dicts[start : start + page_size]
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.get("/{service_id}")
def get_service(service_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    svc_svc = ServiceService(db)
    svc = svc_svc.get(service_id)
    return svc_svc.to_dict(svc)


@router.put("/{service_id}")
def put_service(
    service_id: int,
    payload: ServiceUpdate,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    svc_svc = ServiceService(db)
    svc = svc_svc.update(
        service_id,
        name=payload.name,
        description=payload.description,
        team=payload.team,
    )
    return svc_svc.to_dict(svc)


@router.patch("/{service_id}")
def patch_service(
    service_id: int,
    payload: ServiceUpdate,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    svc_svc = ServiceService(db)
    svc = svc_svc.update(
        service_id,
        name=payload.name,
        description=payload.description,
        team=payload.team,
    )
    return svc_svc.to_dict(svc)


@router.delete("/{service_id}", status_code=204)
def delete_service(service_id: int, db: Session = Depends(get_db)) -> None:
    ServiceService(db).delete(service_id)
