"""Pydantic schemas for mediation agreement requests and responses."""
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class MediationCreate(BaseModel):
    mediator_name: str = Field(..., min_length=2)
    mediator_institution: Optional[str] = None
    party_one_name: str = Field(..., min_length=2)
    party_two_name: str = Field(..., min_length=2)
    dispute_category: Optional[str] = None
    dispute_subject: str = Field(..., min_length=5)
    mutual_concessions: str = Field(..., min_length=5)
    amount: Optional[float] = Field(default=None, ge=0.0)
    payment_schedule: Optional[str] = None
    language: str = Field(default="fr", description="'fr' or 'ar'")
    status: Optional[str] = Field(
        default=None,
        description="Statut initial ; par défaut 'Accord signé / En attente d'homologation'.",
    )
    # Only an administrator may assign another lawyer at creation time.
    assigned_lawyer_id: Optional[str] = None


class MediationTraceOut(BaseModel):
    id: str
    event: str
    status: str
    details: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class MediationOut(BaseModel):
    id: str
    reference: str
    mediator_name: str
    mediator_institution: Optional[str] = None
    party_one_name: str
    party_two_name: str
    dispute_category: Optional[str] = None
    dispute_subject: str
    mutual_concessions: str
    amount: Optional[float] = None
    payment_schedule: Optional[str] = None
    language: str
    status: str
    owner_user_id: Optional[str] = None
    assigned_lawyer_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    traces: List[MediationTraceOut] = Field(default_factory=list)

    class Config:
        from_attributes = True


class MediationListItem(BaseModel):
    reference: str
    mediator_name: str
    party_one_name: str
    party_two_name: str
    dispute_subject: str
    amount: Optional[float] = None
    status: str
    owner_user_id: Optional[str] = None
    assigned_lawyer_id: Optional[str] = None
    created_at: datetime


class MediationAssignmentUpdate(BaseModel):
    assigned_lawyer_id: Optional[str] = Field(
        default=None,
        description="Identifiant de l'avocat assigné ; null pour désassigner.",
    )


class MediationStatusUpdate(BaseModel):
    status: str = Field(..., min_length=2)
    event: Optional[str] = None
    details: Optional[str] = None


class MediationResponse(BaseModel):
    reference: str
    status: str
    message: str
    created_at: datetime
