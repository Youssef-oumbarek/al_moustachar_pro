"""SQLAlchemy models for E-Filing persistence and traceability."""
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, Text, Float, Integer, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from backend.database import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class EFiling(Base):
    """A judicial filing submitted through E-Filing."""
    __tablename__ = "efilings"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    reference = Column(String, unique=True, index=True, nullable=False)
    court_type = Column(String, nullable=False)
    city = Column(String, nullable=False)
    case_category = Column(String, nullable=False)
    plaintiff_name = Column(String, nullable=False)
    plaintiff_id = Column(String, nullable=True)
    plaintiff_address = Column(String, nullable=True)
    defendant_name = Column(String, nullable=False)
    defendant_address = Column(String, nullable=True)
    claim_subject = Column(String, nullable=False)
    claim_facts = Column(Text, nullable=True)
    requested_amount = Column(Float, nullable=True)
    language = Column(String, default="fr")
    status = Column(String, default="submitted", nullable=False)
    # Legacy owner field kept for backward compatibility with existing rows.
    user_id = Column(String, nullable=True, index=True)
    # Canonical ownership and assignment fields used by the access-control layer.
    owner_user_id = Column(String, nullable=True, index=True)
    assigned_lawyer_id = Column(String, nullable=True, index=True)
    created_at = Column(DateTime, default=_utc_now, nullable=False)
    updated_at = Column(DateTime, default=_utc_now, onupdate=_utc_now, nullable=False)

    attachments = relationship(
        "EFilingAttachment", back_populates="efiling", cascade="all, delete-orphan"
    )
    traces = relationship(
        "EFilingTrace", back_populates="efiling", cascade="all, delete-orphan"
    )


class EFilingAttachment(Base):
    """Attachment metadata linked to a filing."""
    __tablename__ = "efiling_attachments"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    efiling_id = Column(String, ForeignKey("efilings.id"), nullable=False, index=True)
    label = Column(String, nullable=False)
    file_name = Column(String, nullable=True)
    file_size = Column(Integer, nullable=True)
    file_path = Column(String, nullable=True)
    created_at = Column(DateTime, default=_utc_now, nullable=False)

    efiling = relationship("EFiling", back_populates="attachments")


class EFilingTrace(Base):
    """Traceability event for a filing (chronology + status + timestamp)."""
    __tablename__ = "efiling_traces"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    efiling_id = Column(String, ForeignKey("efilings.id"), nullable=False, index=True)
    event = Column(String, nullable=False)
    status = Column(String, nullable=False)
    details = Column(Text, nullable=True)
    created_at = Column(DateTime, default=_utc_now, nullable=False)

    efiling = relationship("EFiling", back_populates="traces")