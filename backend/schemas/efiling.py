"""Pydantic schemas for E-Filing requests and responses."""
from datetime import datetime
from typing import Any, List, Optional
from pydantic import BaseModel, Field


class AttachmentIn(BaseModel):
    label: str = Field(..., description="Libellé de la pièce jointe")
    file_name: Optional[str] = None
    file_size: Optional[int] = None
    file_path: Optional[str] = None


class EFilingCreate(BaseModel):
    court_type: str
    city: str
    case_category: str
    plaintiff_name: str
    plaintiff_id: Optional[str] = None
    plaintiff_address: Optional[str] = None
    defendant_name: str
    defendant_address: Optional[str] = None
    claim_subject: str
    claim_facts: Optional[str] = None
    requested_amount: Optional[float] = None
    language: str = Field(default="fr", description="'fr' or 'ar'")
    attachments: List[AttachmentIn] = Field(default_factory=list)
    # Only an administrator may assign another lawyer at creation time.
    assigned_lawyer_id: Optional[str] = None


class AttachmentOut(BaseModel):
    id: str
    label: str
    file_name: Optional[str] = None
    file_size: Optional[int] = None
    file_path: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class TraceOut(BaseModel):
    id: str
    event: str
    status: str
    details: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class EFilingOut(BaseModel):
    id: str
    reference: str
    court_type: str
    city: str
    case_category: str
    plaintiff_name: str
    defendant_name: str
    claim_subject: str
    requested_amount: Optional[float] = None
    language: str
    status: str
    owner_user_id: Optional[str] = None
    assigned_lawyer_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    attachments: List[AttachmentOut] = Field(default_factory=list)
    traces: List[TraceOut] = Field(default_factory=list)

    class Config:
        from_attributes = True


class EFilingListItem(BaseModel):
    reference: str
    court_type: str
    city: str
    case_category: str
    claim_subject: str
    status: str
    owner_user_id: Optional[str] = None
    assigned_lawyer_id: Optional[str] = None
    created_at: datetime


class AssignmentUpdate(BaseModel):
    assigned_lawyer_id: Optional[str] = Field(
        default=None,
        description="Identifiant de l'avocat assigné ; null pour désassigner.",
    )


class StatusUpdate(BaseModel):
    status: str = Field(..., description="New status (e.g. submitted, registered, notified, heard, decided, closed)")
    event: Optional[str] = None
    details: Optional[str] = None


class EFilingResponse(BaseModel):
    reference: str
    status: str
    message: str
    created_at: datetime