import datetime
import enum

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import relationship

from app.database import Base


class ServiceStatus(str, enum.Enum):
    operational = "operational"
    degraded = "degraded"
    outage = "outage"


class IncidentSeverity(str, enum.Enum):
    SEV1 = "SEV1"
    SEV2 = "SEV2"
    SEV3 = "SEV3"


class IncidentStatus(str, enum.Enum):
    open = "open"
    investigating = "investigating"
    resolved = "resolved"


class Service(Base):
    __tablename__ = "services"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, default="")
    team = Column(String(255), default="")
    # 'status' column exists for schema compatibility but is NEVER set directly
    # by callers — ServiceService.get_status() always derives it from open
    # incidents (BR-01). The API never exposes a setter for this field.
    status = Column(
        SAEnum(ServiceStatus),
        default=ServiceStatus.operational,
        nullable=False,
    )

    incidents = relationship("Incident", back_populates="service")


class Incident(Base):
    __tablename__ = "incidents"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, default="")
    severity = Column(SAEnum(IncidentSeverity), nullable=False)
    status = Column(SAEnum(IncidentStatus), default=IncidentStatus.open, nullable=False)
    service_id = Column(Integer, ForeignKey("services.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(
        DateTime,
        default=datetime.datetime.utcnow,
        onupdate=datetime.datetime.utcnow,
    )
    resolved_at = Column(DateTime, nullable=True)

    service = relationship("Service", back_populates="incidents")
    timeline = relationship(
        "TimelineEntry",
        back_populates="incident",
        order_by="TimelineEntry.timestamp",
    )


class TimelineEntry(Base):
    __tablename__ = "timeline_entries"

    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(Integer, ForeignKey("incidents.id"), nullable=False)
    actor = Column(String(255), default="OPSBOARD_DEMO_USER")
    comment = Column(Text, default="")
    from_status = Column(SAEnum(IncidentStatus), nullable=True)
    to_status = Column(SAEnum(IncidentStatus), nullable=True)
    # 'timestamp' is the canonical field name used in API responses (BR-04)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    incident = relationship("Incident", back_populates="timeline")
