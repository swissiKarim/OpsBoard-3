"""REST API endpoints for Incidents."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, field_validator
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import IncidentSeverity, IncidentStatus
from app.services.incident_service import ACTOR, IncidentService, InvalidTransitionError

router = APIRouter(prefix="/api/incidents", tags=["incidents"])


class IncidentCreate(BaseModel):
    title: str
    service_id: int
    severity: str
    description: str = ""

    @field_validator("title")
    @classmethod
    def title_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("title must not be empty")
        return v

    @field_validator("severity")
    @classmethod
    def severity_valid(cls, v: str) -> str:
        valid = {s.value for s in IncidentSeverity}
        if v not in valid:
            raise ValueError(f"severity must be one of {sorted(valid)}")
        return v


class IncidentUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    severity: str | None = None


class StatusTransition(BaseModel):
    new_status: str
    comment: str = ""
    actor: str = ACTOR

    @field_validator("new_status")
    @classmethod
    def status_valid(cls, v: str) -> str:
        valid = {s.value for s in IncidentStatus}
        if v not in valid:
            raise ValueError(f"new_status must be one of {sorted(valid)}")
        return v


@router.post("/", status_code=201)
def create_incident(payload: IncidentCreate, db: Session = Depends(get_db)) -> dict[str, Any]:
    inc_svc = IncidentService(db)
    incident = inc_svc.create(
        title=payload.title,
        service_id=payload.service_id,
        severity=payload.severity,
        description=payload.description,
    )
    return inc_svc.to_dict(incident)


@router.get("/")
def list_incidents(
    page: int = 1,
    status: str | None = None,
    severity: str | None = None,
    service_id: int | None = None,
    search: str | None = None,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    inc_svc = IncidentService(db)
    result = inc_svc.list(
        page=page,
        status=IncidentStatus(status) if status else None,
        severity=IncidentSeverity(severity) if severity else None,
        service_id=service_id,
        search=search,
    )
    result["items"] = [inc_svc.to_dict(i) for i in result["items"]]
    return result


@router.get("/{incident_id}")
def get_incident(incident_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    inc_svc = IncidentService(db)
    incident = inc_svc.get(incident_id)
    return inc_svc.to_dict(incident)


@router.patch("/{incident_id}")
def patch_incident(
    incident_id: int,
    payload: IncidentUpdate,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    inc_svc = IncidentService(db)
    incident = inc_svc.update(
        incident_id,
        title=payload.title,
        description=payload.description,
        severity=payload.severity,
    )
    return inc_svc.to_dict(incident)


@router.put("/{incident_id}")
def update_incident(
    incident_id: int,
    payload: IncidentUpdate,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    inc_svc = IncidentService(db)
    incident = inc_svc.update(
        incident_id,
        title=payload.title,
        description=payload.description,
        severity=payload.severity,
    )
    return inc_svc.to_dict(incident)


@router.post("/{incident_id}/status")
def change_status(
    incident_id: int,
    payload: StatusTransition,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    inc_svc = IncidentService(db)
    try:
        incident = inc_svc.change_status(
            incident_id=incident_id,
            to_status=payload.new_status,
            comment=payload.comment,
            actor=payload.actor,
        )
    except InvalidTransitionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return inc_svc.to_dict(incident)


@router.delete("/{incident_id}", status_code=204)
def delete_incident(incident_id: int, db: Session = Depends(get_db)) -> None:
    IncidentService(db).delete(incident_id)
