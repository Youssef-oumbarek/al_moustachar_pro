"""SQLAlchemy models for mediation agreements and traceability."""
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, Text, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from backend.database import Base

DEFAULT_MEDIATION_STATUS = "Accord signé / En attente d'homologation"


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Mediation(Base):
    """A transactional mediation agreement (procès-verbal de conciliation)."""

    __tablename__ = "mediations"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    reference = Column(String, unique=True, index=True, nullable=False)
    mediator_name = Column(String, nullable=False)
    mediator_institution = Column(String, nullable=True)
    party_one_name = Column(String, nullable=False)
    party_two_name = Column(String, nullable=False)
    dispute_category = Column(String, nullable=True)
    dispute_subject = Column(Text, nullable=False)
    mutual_concessions = Column(Text, nullable=False)
    amount = Column(Float, nullable=True)
    payment_schedule = Column(Text, nullable=True)
    language = Column(String, default="fr", nullable=False)
    status = Column(String, default=DEFAULT_MEDIATION_STATUS, nullable=False)
    # Legacy owner field kept for backward compatibility with existing rows.
    user_id = Column(String, nullable=True, index=True)
    # Canonical ownership and assignment fields used by the access-control layer.
    owner_user_id = Column(String, nullable=True, index=True)
    assigned_lawyer_id = Column(String, nullable=True, index=True)
    created_at = Column(DateTime, default=_utc_now, nullable=False)
    updated_at = Column(DateTime, default=_utc_now, onupdate=_utc_now, nullable=False)

    traces = relationship(
        "MediationTrace", back_populates="mediation", cascade="all, delete-orphan"
    )


class MediationTrace(Base):
    """Traceability event for a mediation agreement (chronology + status + timestamp)."""

    __tablename__ = "mediation_traces"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    mediation_id = Column(
        String, ForeignKey("mediations.id"), nullable=False, index=True
    )
    event = Column(String, nullable=False)
    status = Column(String, nullable=False)
    details = Column(Text, nullable=True)
    created_at = Column(DateTime, default=_utc_now, nullable=False)

    mediation = relationship("Mediation", back_populates="traces")
