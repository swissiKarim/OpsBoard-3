"""Incident CRUD, state machine (BR-02/BR-03) and timeline (BR-04)."""
from __future__ import annotations

import datetime
from typing import Any

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import Incident, IncidentSeverity, IncidentStatus, Service, TimelineEntry

PAGE_SIZE = 20

ACTOR = "OPSBOARD_DEMO_USER"

# BR-02: valid transitions
VALID_TRANSITIONS: dict[IncidentStatus, set[IncidentStatus]] = {
    IncidentStatus.open: {IncidentStatus.investigating},
    IncidentStatus.investigating: {IncidentStatus.resolved},
    IncidentStatus.resolved: set(),  # terminal state — no further transitions
}


class InvalidTransitionError(Exception):
    """Raised when an invalid state transition is attempted (BR-02/BR-03)."""

    def __init__(self, from_status: IncidentStatus, to_status: IncidentStatus) -> None:
        self.from_status = from_status
        self.to_status = to_status
        super().__init__(
            f"Invalid transition: {from_status.value} -> {to_status.value}"
        )


class IncidentService:
    def __init__(self, db: Session) -> None:
        self.db = db

    # ------------------------------------------------------------------
    # BR-02 / BR-03: state machine enforcement
    # ------------------------------------------------------------------

    def _validate_transition(
        self, from_status: IncidentStatus, to_status: IncidentStatus
    ) -> None:
        """Raise InvalidTransitionError if the transition is not allowed."""
        allowed = VALID_TRANSITIONS.get(from_status, set())
        if to_status not in allowed:
            raise InvalidTransitionError(from_status, to_status)

    # ------------------------------------------------------------------
    # BR-04: timeline entry creation
    # ------------------------------------------------------------------

    def _create_timeline_entry(
        self,
        incident_id: int,
        from_status: IncidentStatus,
        to_status: IncidentStatus,
        comment: str = "",
        actor: str = ACTOR,
    ) -> TimelineEntry:
        entry = TimelineEntry(
            incident_id=incident_id,
            actor=actor,
            comment=comment,
            from_status=from_status,
            to_status=to_status,
            timestamp=datetime.datetime.utcnow(),
        )
        self.db.add(entry)
        return entry

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------

    def create(
        self,
        title: str,
        service_id: int,
        severity: IncidentSeverity | str,
        description: str = "",
    ) -> Incident:
        # Validate service exists
        svc = self.db.query(Service).filter(Service.id == service_id).first()
        if svc is None:
            raise HTTPException(status_code=404, detail="Service not found")

        if isinstance(severity, str):
            try:
                severity = IncidentSeverity(severity)
            except ValueError:
                raise HTTPException(
                    status_code=422,
                    detail=f"Invalid severity: {severity}. Must be SEV1, SEV2 or SEV3.",
                )

        incident = Incident(
            title=title,
            service_id=service_id,
            severity=severity,
            status=IncidentStatus.open,
            description=description,
            created_at=datetime.datetime.utcnow(),
            updated_at=datetime.datetime.utcnow(),
        )
        self.db.add(incident)
        self.db.flush()  # get incident.id before creating timeline entry

        # BR-04: initial "created" timeline entry
        self._create_timeline_entry(
            incident_id=incident.id,
            from_status=IncidentStatus.open,
            to_status=IncidentStatus.open,
            comment="Incident created",
        )
        self.db.commit()
        self.db.refresh(incident)
        return incident

    def get(self, incident_id: int) -> Incident:
        incident = self.db.query(Incident).filter(Incident.id == incident_id).first()
        if incident is None:
            raise HTTPException(status_code=404, detail="Incident not found")
        return incident

    def list(
        self,
        page: int = 1,
        search: str | None = None,
        **filters: Any,
    ) -> dict[str, Any]:
        """Return paginated list of incidents (BR-05: max 20 per page).

        Supported filter kwargs: status, severity, service_id.
        Optional search kwarg performs a case-insensitive title/description search.
        """
        q = self.db.query(Incident)
        for field, value in filters.items():
            if value is not None and hasattr(Incident, field):
                q = q.filter(getattr(Incident, field) == value)
        if search:
            term = f"%{search}%"
            q = q.filter(
                Incident.title.ilike(term) | Incident.description.ilike(term)
            )
        total = q.count()
        items = (
            q.order_by(Incident.updated_at.desc())
            .offset((page - 1) * PAGE_SIZE)
            .limit(PAGE_SIZE)
            .all()
        )
        return {"items": items, "total": total, "page": page, "page_size": PAGE_SIZE}

    def change_status(
        self,
        incident_id: int,
        to_status: IncidentStatus | str,
        comment: str = "",
        actor: str = ACTOR,
    ) -> Incident:
        """Transition incident status enforcing BR-02/BR-03; always creates a TimelineEntry (BR-04)."""
        incident = self.get(incident_id)

        if isinstance(to_status, str):
            try:
                to_status = IncidentStatus(to_status)
            except ValueError:
                raise HTTPException(
                    status_code=422,
                    detail=f"Invalid status: {to_status}.",
                )

        # BR-02/BR-03: validate transition; raises InvalidTransitionError on failure
        self._validate_transition(incident.status, to_status)

        from_status = incident.status
        incident.status = to_status
        incident.updated_at = datetime.datetime.utcnow()

        if to_status == IncidentStatus.resolved:
            incident.resolved_at = datetime.datetime.utcnow()

        # BR-04: mandatory timeline entry
        self._create_timeline_entry(
            incident_id=incident.id,
            from_status=from_status,
            to_status=to_status,
            comment=comment,
            actor=actor,
        )
        self.db.commit()
        self.db.refresh(incident)
        return incident

    def update(
        self,
        incident_id: int,
        title: str | None = None,
        description: str | None = None,
        severity: IncidentSeverity | str | None = None,
    ) -> Incident:
        incident = self.get(incident_id)
        if title is not None:
            incident.title = title
        if description is not None:
            incident.description = description
        if severity is not None:
            if isinstance(severity, str):
                try:
                    severity = IncidentSeverity(severity)
                except ValueError:
                    raise HTTPException(
                        status_code=422,
                        detail=f"Invalid severity: {severity}.",
                    )
            incident.severity = severity
        incident.updated_at = datetime.datetime.utcnow()
        self.db.commit()
        self.db.refresh(incident)
        return incident

    def delete(self, incident_id: int) -> None:
        incident = self.get(incident_id)
        self.db.delete(incident)
        self.db.commit()

    def to_dict(self, incident: Incident) -> dict[str, Any]:
        """Serialize an Incident including its timeline entries."""
        return {
            "id": incident.id,
            "title": incident.title,
            "description": incident.description,
            "severity": incident.severity.value if incident.severity else None,
            "status": incident.status.value if incident.status else None,
            "service_id": incident.service_id,
            "created_at": incident.created_at.isoformat() if incident.created_at else None,
            "updated_at": incident.updated_at.isoformat() if incident.updated_at else None,
            "resolved_at": incident.resolved_at.isoformat() if incident.resolved_at else None,
            "timeline": [
                {
                    "id": e.id,
                    "actor": e.actor,
                    "comment": e.comment,
                    "timestamp": e.timestamp.isoformat() if e.timestamp else None,
                    "from_status": e.from_status.value if e.from_status else None,
                    "to_status": e.to_status.value if e.to_status else None,
                }
                for e in incident.timeline
            ],
        }
