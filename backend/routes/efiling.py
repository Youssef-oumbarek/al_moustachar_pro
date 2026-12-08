"""E-Filing (إيداع الطلبات) REST routes with persistence and traceability."""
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
from backend.models.efiling import EFiling, EFilingAttachment, EFilingTrace
from backend.schemas.efiling import (
    AssignmentUpdate,
    EFilingCreate,
    EFilingListItem,
    EFilingOut,
    EFilingResponse,
    StatusUpdate,
)

router = APIRouter(prefix="/efiling", tags=["E-Filing (إيداع الطلبات)"])


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _make_reference(city: str) -> str:
    latin = "".join(ch for ch in city if ch.isalnum())[:3].upper() or "MAR"
    rand = uuid.uuid4().hex[:6].upper()
    return f"EF-{_utc_now().strftime('%Y%m%d')}-{latin}-{rand}"


def _add_trace(db: Session, efiling: EFiling, event: str, status: str, details: Optional[str] = None) -> None:
    db.add(
        EFilingTrace(
            efiling_id=efiling.id,
            event=event,
            status=status,
            details=details,
        )
    )


@router.post("", response_model=EFilingResponse, status_code=status.HTTP_201_CREATED)
def create_efiling(
    payload: EFilingCreate,
    db: Session = Depends(get_db),
    current_user: TokenData = Depends(require_authenticated_user),
) -> Any:
    """Register a new judicial filing and persist it with its attachments and first trace."""
    reference = _make_reference(payload.city)
    while db.query(EFiling).filter(EFiling.reference == reference).first():
        reference = _make_reference(payload.city)

    assigned_lawyer_id = None
    if is_admin_role(current_user.role):
        assigned_lawyer_id = payload.assigned_lawyer_id or None
    elif has_legal_privileges(current_user.role):
        # A lawyer filing a case takes it under their own responsibility.
        assigned_lawyer_id = current_user.user_id

    efiling = EFiling(
        reference=reference,
        court_type=payload.court_type,
        city=payload.city,
        case_category=payload.case_category,
        plaintiff_name=payload.plaintiff_name,
        plaintiff_id=payload.plaintiff_id,
        plaintiff_address=payload.plaintiff_address,
        defendant_name=payload.defendant_name,
        defendant_address=payload.defendant_address,
        claim_subject=payload.claim_subject,
        claim_facts=payload.claim_facts,
        requested_amount=payload.requested_amount,
        language=payload.language,
        status="submitted",
        user_id=current_user.user_id,
        owner_user_id=current_user.user_id,
        assigned_lawyer_id=assigned_lawyer_id,
    )
    db.add(efiling)
    db.flush()

    for att in payload.attachments:
        db.add(
            EFilingAttachment(
                efiling_id=efiling.id,
                label=att.label,
                file_name=att.file_name,
                file_size=att.file_size,
                file_path=att.file_path,
            )
        )

    _add_trace(
        db,
        efiling,
        event="Dépôt électronique enregistré",
        status="submitted",
        details=f"Requête déposée auprès du {payload.court_type} de {payload.city}.",
    )

    db.commit()
    db.refresh(efiling)
    return EFilingResponse(
        reference=efiling.reference,
        status=efiling.status,
        message="Votre requête a été enregistrée avec succès.",
        created_at=efiling.created_at,
    )


@router.get("", response_model=List[EFilingListItem])
def list_efilings(
    db: Session = Depends(get_db),
    current_user: TokenData = Depends(require_authenticated_user),
) -> Any:
    """List filings according to the caller's role perimeter."""
    query = scope_query(db.query(EFiling), EFiling, current_user)
    rows = query.order_by(EFiling.created_at.desc()).limit(50).all()
    return [
        EFilingListItem(
            reference=r.reference,
            court_type=r.court_type,
            city=r.city,
            case_category=r.case_category,
            claim_subject=r.claim_subject,
            status=r.status,
            owner_user_id=r.owner_user_id,
            assigned_lawyer_id=r.assigned_lawyer_id,
            created_at=r.created_at,
        )
        for r in rows
    ]


@router.get("/{reference}", response_model=EFilingOut)
def get_efiling(
    reference: str,
    db: Session = Depends(get_db),
    current_user: TokenData = Depends(require_authenticated_user),
) -> Any:
    """Return filing detail with attachments and full traceability log."""
    efiling = db.query(EFiling).filter(EFiling.reference == reference).first()
    if not efiling or not can_access_record(efiling, current_user):
        # 404 avoids leaking the existence of another account's dossier.
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dossier introuvable.",
        )
    return efiling


@router.patch("/{reference}/status", response_model=EFilingOut)
def update_efiling_status(
    reference: str,
    payload: StatusUpdate,
    db: Session = Depends(get_db),
    current_user: TokenData = Depends(require_authenticated_user),
) -> Any:
    """Update filing status within the caller's perimeter and append a trace."""
    if not has_legal_privileges(current_user.role):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès réservé aux avocats et administrateurs.",
        )
    efiling = db.query(EFiling).filter(EFiling.reference == reference).first()
    if not efiling or not can_access_record(efiling, current_user):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dossier introuvable.",
        )

    details = payload.details
    if not is_admin_role(current_user.role) and efiling.assigned_lawyer_id is None:
        # A lawyer handling an unassigned dossier claims it automatically.
        efiling.assigned_lawyer_id = current_user.user_id
        claim_note = (
            f"Dossier pris en charge par {current_user.email}."
            if efiling.language != "ar"
            else f"تم تكليف الملف بالأستاذ(ة) {current_user.email}."
        )
        details = f"{details} {claim_note}".strip() if details else claim_note

    previous_status = efiling.status
    efiling.status = payload.status
    efiling.updated_at = _utc_now()

    event = payload.event or f"Statut mis à jour : {previous_status} → {payload.status}"
    _add_trace(db, efiling, event=event, status=payload.status, details=details)

    db.commit()
    db.refresh(efiling)
    return efiling


@router.patch("/{reference}/assign", response_model=EFilingOut)
def assign_efiling(
    reference: str,
    payload: AssignmentUpdate,
    db: Session = Depends(get_db),
    current_user: TokenData = Depends(require_authenticated_user),
) -> Any:
    """Assign or unassign a lawyer on a filing (administrator only)."""
    if not is_admin_role(current_user.role):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Seul un administrateur peut assigner un avocat.",
        )
    efiling = db.query(EFiling).filter(EFiling.reference == reference).first()
    if not efiling:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dossier introuvable.",
        )

    previous_lawyer = efiling.assigned_lawyer_id
    efiling.assigned_lawyer_id = payload.assigned_lawyer_id or None
    efiling.updated_at = _utc_now()

    _add_trace(
        db,
        efiling,
        event=(
            "Affectation avocat mise à jour : "
            f"{previous_lawyer or 'non assigné'} → "
            f"{efiling.assigned_lawyer_id or 'non assigné'}"
        ),
        status=efiling.status,
        details=f"Action administrative effectuée par {current_user.email}.",
    )

    db.commit()
    db.refresh(efiling)
    return efiling