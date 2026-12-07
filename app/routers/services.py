"""REST API endpoints for Services."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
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
    sort: str = "name",
    order: str = "asc",
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    svc_svc = ServiceService(db)
    status_enum = ServiceStatus(status) if status and status in (s.value for s in ServiceStatus) else None
    result = svc_svc.list(page=page, search=search, status=status_enum, sort=sort, order=order)
    result["items"] = [svc_svc.to_dict(s) for s in result["items"]]
    return result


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
