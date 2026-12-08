"""Human-in-the-Loop (HITL) jurist review endpoints."""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from backend.auth import TokenData, require_jurist_role
from backend.config import settings
from orchestration.adapters.astra_client import AstraDBAdapter

router = APIRouter(prefix="/reviews", tags=["Validation Juriste (HITL)"])


class ReviewDecisionRequest(BaseModel):
    decision: str = Field(..., description="'approved', 'rejected' ou 'modified'")
    jurist_comment: str = Field(..., min_length=3, description="Commentaire ou référence légale ajoutée par le juriste.")
    modified_answer: Optional[str] = Field(None, description="Réponse corrigée par le juriste si modifiée.")


class PendingReviewItem(BaseModel):
    review_id: str
    session_id: str
    question: str
    language: str
    candidate_answer: str
    confidence: float
    created_at: str


# In-memory store fallback for instant testing
MOCK_PENDING_REVIEWS = [
    {
        "review_id": "rev_001",
        "session_id": "ses_001",
        "question": "هل تسقط الحضانة عن الأم إذا تزوجت بأجنبي عن المحضون في القانون الجديد؟",
        "language": "ar",
        "candidate_answer": "تسقط الحضانة في حالات معينة وفق المادة 175 من مدونة الأسرة إلا إذا كان زوجها محرماً للمحضون...",
        "confidence": 0.58,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
]


@router.get("/pending", response_model=List[PendingReviewItem])
def list_pending_reviews(
    current_user: TokenData = Depends(require_jurist_role),
):
    """Retrieve list of legal queries requiring Human-in-the-Loop jurist review."""
    try:
        astra = AstraDBAdapter()
        col = astra.get_collection("hitl_reviews")
        docs = list(col.find({"status": "pending"}, limit=20))
        if docs:
            return [
                PendingReviewItem(
                    review_id=str(d.get("_id", d.get("review_id", "rev"))),
                    session_id=d.get("session_id", ""),
                    question=d.get("question", ""),
                    language=d.get("language", "ar"),
                    candidate_answer=d.get("candidate_answer", ""),
                    confidence=d.get("confidence", 0.5),
                    created_at=d.get("created_at", datetime.now(timezone.utc).isoformat()),
                )
                for d in docs
            ]
    except Exception:
        if settings.PRODUCTION:
            raise HTTPException(status_code=503, detail="Service de revue indisponible.") from None
        pass

    if settings.PRODUCTION:
        return []
    return [PendingReviewItem(**item) for item in MOCK_PENDING_REVIEWS]


@router.post("/{review_id}/decide")
def submit_jurist_decision(
    review_id: str,
    req: ReviewDecisionRequest,
    current_user: TokenData = Depends(require_jurist_role),
):
    """Jurist records approval, modification, or rejection of candidate answer."""
    decision_payload = {
        "review_id": review_id,
        "reviewed_by": current_user.email,
        "decision": req.decision,
        "comment": req.jurist_comment,
        "modified_answer": req.modified_answer,
        "decided_at": datetime.now(timezone.utc).isoformat(),
    }

    try:
        astra = AstraDBAdapter()
        astra.log_audit_event("jurist_hitl_decision", decision_payload)
    except Exception:
        if settings.PRODUCTION:
            raise HTTPException(status_code=503, detail="La décision n’a pas pu être enregistrée.") from None
        pass

    return {
        "status": "success",
        "message": f"Décision '{req.decision}' enregistrée pour la revue {review_id}.",
        "data": decision_payload,
    }
