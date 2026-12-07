"""Service CRUD and status derivation (BR-01)."""
from __future__ import annotations

from typing import Any

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import Incident, IncidentSeverity, IncidentStatus, Service, ServiceStatus

PAGE_SIZE = 20


class ServiceService:
    def __init__(self, db: Session) -> None:
        self.db = db

    # ------------------------------------------------------------------
    # BR-01: status derivation — never stored, always computed
    # ------------------------------------------------------------------

    def get_status(self, service_id: int) -> ServiceStatus:
        """Derive service status from open incidents.

        Rules (BR-01):
        - outage   if any open incident has SEV1
        - degraded if any open incident has SEV2 or SEV3
        - operational otherwise
        """
        open_incidents = (
            self.db.query(Incident)
            .filter(
                Incident.service_id == service_id,
                Incident.status != IncidentStatus.resolved,
            )
            .all()
        )
        severities = {i.severity for i in open_incidents}
        if IncidentSeverity.SEV1 in severities:
            return ServiceStatus.outage
        if IncidentSeverity.SEV2 in severities or IncidentSeverity.SEV3 in severities:
            return ServiceStatus.degraded
        return ServiceStatus.operational

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------

    def create(self, name: str, description: str = "", team: str = "") -> Service:
        svc = Service(name=name, description=description, team=team)
        self.db.add(svc)
        self.db.commit()
        self.db.refresh(svc)
        return svc

    def get(self, service_id: int) -> Service:
        svc = self.db.query(Service).filter(Service.id == service_id).first()
        if svc is None:
            raise HTTPException(status_code=404, detail="Service not found")
        return svc

    def list(
        self,
        page: int = 1,
        search: str | None = None,
        status: "ServiceStatus | None" = None,
        sort: str = "name",
        order: str = "asc",
        **filters: Any,
    ) -> dict[str, Any]:
        """Return paginated list of services (BR-05: max 20 per page)."""
        q = self.db.query(Service)
        # Full-text search on name, team and description
        if search:
            term = f"%{search}%"
            q = q.filter(
                (Service.name.ilike(term))
                | (Service.team.ilike(term))
                | (Service.description.ilike(term))
            )
        # Status filter — derived status is computed, but we can filter by stored status
        if status is not None:
            q = q.filter(Service.status == status)
        # Apply any extra kwargs filters
        for field, value in filters.items():
            if value is not None and hasattr(Service, field):
                q = q.filter(getattr(Service, field) == value)
        # Sorting
        _sort_map = {"name": Service.name, "team": Service.team, "status": Service.status}
        sort_col = _sort_map.get(sort, Service.name)
        if order == "desc":
            q = q.order_by(sort_col.desc())
        else:
            q = q.order_by(sort_col.asc())
        total = q.count()
        items = q.offset((page - 1) * PAGE_SIZE).limit(PAGE_SIZE).all()
        return {"items": items, "total": total, "page": page, "page_size": PAGE_SIZE}

    def update(
        self,
        service_id: int,
        name: str | None = None,
        description: str | None = None,
        team: str | None = None,
    ) -> Service:
        svc = self.get(service_id)
        if name is not None:
            svc.name = name
        if description is not None:
            svc.description = description
        if team is not None:
            svc.team = team
        self.db.commit()
        self.db.refresh(svc)
        return svc

    def delete(self, service_id: int) -> None:
        svc = self.get(service_id)
        self.db.delete(svc)
        self.db.commit()

    def to_dict(self, svc: Service) -> dict[str, Any]:
        """Serialize a Service including the derived status."""
        return {
            "id": svc.id,
            "name": svc.name,
            "description": svc.description,
            "team": svc.team,
            "status": self.get_status(svc.id).value,
        }
