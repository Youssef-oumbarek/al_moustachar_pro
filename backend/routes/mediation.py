"""Mediation agreement REST routes with persistence and traceability."""
import uuid
from datetime import datetime, timezone
from typing import Any, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.access import can_access_record, scope_query
from backend.auth import (
    TokenData,
    has_legal_privileges,
    is_admin_role,
    require_authenticated_user,
)
from backend.database import get_db
from backend.models.mediation import (
    DEFAULT_MEDIATION_STATUS,
    Mediation,
    MediationTrace,
)
from backend.schemas.mediation import (
    MediationAssignmentUpdate,
    MediationCreate,
    MediationListItem,
    MediationOut,
    MediationResponse,
    MediationStatusUpdate,
)

router = APIRouter(prefix="/mediation", tags=["Médiation & Conciliation (الوساطة والصلح)"])


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _make_reference() -> str:
    return f"MED-{_utc_now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:4].upper()}"


def _add_trace(
    db: Session,
    mediation: Mediation,
    event: str,
    status: str,
    details: Optional[str] = None,
) -> None:
    db.add(
        MediationTrace(
            mediation_id=mediation.id,
            event=event,
            status=status,
            details=details,
        )
    )


@router.post("", response_model=MediationResponse, status_code=status.HTTP_201_CREATED)
def create_mediation(
    payload: MediationCreate,
    db: Session = Depends(get_db),
    current_user: TokenData = Depends(require_authenticated_user),
) -> Any:
    """Register a mediation agreement and persist its first trace automatically."""
    reference = _make_reference()
    while db.query(Mediation).filter(Mediation.reference == reference).first():
        reference = _make_reference()

    assigned_lawyer_id = None
    if is_admin_role(current_user.role):
        assigned_lawyer_id = payload.assigned_lawyer_id or None
    elif has_legal_privileges(current_user.role):
        assigned_lawyer_id = current_user.user_id

    initial_status = payload.status or DEFAULT_MEDIATION_STATUS
    mediation = Mediation(
        reference=reference,
        mediator_name=payload.mediator_name,
        mediator_institution=payload.mediator_institution,
        party_one_name=payload.party_one_name,
        party_two_name=payload.party_two_name,
        dispute_category=payload.dispute_category,
        dispute_subject=payload.dispute_subject,
        mutual_concessions=payload.mutual_concessions,
        amount=payload.amount,
        payment_schedule=payload.payment_schedule,
        language=payload.language,
        status=initial_status,
        user_id=current_user.user_id,
        owner_user_id=current_user.user_id,
        assigned_lawyer_id=assigned_lawyer_id,
    )
    db.add(mediation)
    db.flush()

    if payload.language == "ar":
        event = "تم تسجيل محضر الصلح الاتفاقي"
        details = f"تم توليد محضر اتفاق تحت إشراف {payload.mediator_name}."
    else:
        event = "Procès-verbal d'accord enregistré"
        details = f"Accord transactionnel généré sous l'égide de {payload.mediator_name}."

    _add_trace(db, mediation, event=event, status=initial_status, details=details)

    db.commit()
    db.refresh(mediation)

    message = (
        "تم تسجيل محضر الصلح بنجاح."
        if payload.language == "ar"
        else "Votre procès-verbal d'accord a été enregistré avec succès."
    )
    return MediationResponse(
        reference=mediation.reference,
        status=mediation.status,
        message=message,
        created_at=mediation.created_at,
    )


@router.get("", response_model=List[MediationListItem])
def list_mediations(
    db: Session = Depends(get_db),
    current_user: TokenData = Depends(require_authenticated_user),
) -> Any:
    """List mediation agreements according to the caller's role perimeter."""
    query = scope_query(db.query(Mediation), Mediation, current_user)
    rows = query.order_by(Mediation.created_at.desc()).limit(50).all()
    return [
        MediationListItem(
            reference=r.reference,
            mediator_name=r.mediator_name,
            party_one_name=r.party_one_name,
            party_two_name=r.party_two_name,
            dispute_subject=r.dispute_subject,
            amount=r.amount,
            status=r.status,
            owner_user_id=r.owner_user_id,
            assigned_lawyer_id=r.assigned_lawyer_id,
            created_at=r.created_at,
        )
        for r in rows
    ]


@router.get("/{reference}", response_model=MediationOut)
def get_mediation(
    reference: str,
    db: Session = Depends(get_db),
    current_user: TokenData = Depends(require_authenticated_user),
) -> Any:
    """Return a mediation agreement with its full traceability log."""
    mediation = db.query(Mediation).filter(Mediation.reference == reference).first()
    if not mediation or not can_access_record(mediation, current_user):
        # 404 avoids leaking the existence of another account's agreement.
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Accord de médiation introuvable.",
        )
    return mediation


@router.patch("/{reference}/status", response_model=MediationOut)
def update_mediation_status(
    reference: str,
    payload: MediationStatusUpdate,
    db: Session = Depends(get_db),
    current_user: TokenData = Depends(require_authenticated_user),
) -> Any:
    """Update a mediation status within the caller's perimeter and append a trace."""
    if not has_legal_privileges(current_user.role):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès réservé aux avocats et administrateurs.",
        )
    mediation = db.query(Mediation).filter(Mediation.reference == reference).first()
    if not mediation or not can_access_record(mediation, current_user):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Accord de médiation introuvable.",
        )

    details = payload.details
    if not is_admin_role(current_user.role) and mediation.assigned_lawyer_id is None:
        # A lawyer handling an unassigned agreement claims it automatically.
        mediation.assigned_lawyer_id = current_user.user_id
        claim_note = (
            f"Accord pris en charge par {current_user.email}."
            if mediation.language != "ar"
            else f"تم تكليف المحضر بالأستاذ(ة) {current_user.email}."
        )
        details = f"{details} {claim_note}".strip() if details else claim_note

    previous_status = mediation.status
    mediation.status = payload.status
    mediation.updated_at = _utc_now()

    if payload.event:
        event = payload.event
    elif mediation.language == "ar":
        event = f"تحديث الحالة: {previous_status} → {payload.status}"
    else:
        event = f"Statut mis à jour : {previous_status} → {payload.status}"

    _add_trace(
        db,
        mediation,
        event=event,
        status=payload.status,
        details=details,
    )

    db.commit()
    db.refresh(mediation)
    return mediation


@router.patch("/{reference}/assign", response_model=MediationOut)
def assign_mediation(
    reference: str,
    payload: MediationAssignmentUpdate,
    db: Session = Depends(get_db),
    current_user: TokenData = Depends(require_authenticated_user),
) -> Any:
    """Assign or unassign a lawyer on a mediation agreement (administrator only)."""
    if not is_admin_role(current_user.role):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Seul un administrateur peut assigner un avocat.",
        )
    mediation = db.query(Mediation).filter(Mediation.reference == reference).first()
    if not mediation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Accord de médiation introuvable.",
        )

    previous_lawyer = mediation.assigned_lawyer_id
    mediation.assigned_lawyer_id = payload.assigned_lawyer_id or None
    mediation.updated_at = _utc_now()

    _add_trace(
        db,
        mediation,
        event=(
            "Affectation avocat mise à jour : "
            f"{previous_lawyer or 'non assigné'} → "
            f"{mediation.assigned_lawyer_id or 'non assigné'}"
        ),
        status=mediation.status,
        details=f"Action administrative effectuée par {current_user.email}.",
    )

    db.commit()
    db.refresh(mediation)
    return mediation
