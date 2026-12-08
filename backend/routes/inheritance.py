"""Inheritance calculation endpoints (Livre VI de la Moudawana)."""

import json
import logging

from fastapi import APIRouter
from pydantic import BaseModel, Field
from typing import List, Optional

from agents.inheritance_agent.calculator import calculate_inheritance, InheritanceCalculationResult

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/inheritance", tags=["Calcul Successoral (الميراث)"])


class InheritanceRequest(BaseModel):
    deceased_gender: str = Field(..., description="'M' (homme décédé) ou 'F' (femme décédée).")
    total_assets: float = Field(..., ge=0.0, description="Montant brut total des biens/terres/fonds (MAD).")
    debts: float = Field(0.0, ge=0.0, description="Dettes à déduire en priorité selon l'Art. 322.")
    num_wives_married: int = Field(0, ge=0, le=4, description="Nombre d'épouses survivantes.")
    num_wives_divorced: int = Field(0, ge=0, description="Épouses divorcées en période de vidde (Idda).")
    num_sons: int = Field(0, ge=0, description="Nombre de fils vivants.")
    num_daughters: int = Field(0, ge=0, description="Nombre de filles vivantes.")
    has_father: bool = Field(False, description="Le père du défunt est-il vivant ?")
    has_mother: bool = Field(False, description="La mère du défunt est-elle vivante ?")
    has_surviving_husband: bool = Field(
        False,
        description="Époux survivant déclaré explicitement (défunte femme). Jamais attribué par défaut.",
    )
    language: str = Field("fr", description="Langue des libellés : 'fr' ou 'ar'.")


@router.post("/calculate", response_model=InheritanceCalculationResult)
def calculate_estate_distribution(req: InheritanceRequest):
    """Compute exact Islamic estate distribution under the Moroccan Family Code."""
    # Accept an external result only when it is complete, schema-valid and
    # arithmetically reconciled. Otherwise the deterministic calculator wins.
    try:
        from orchestration.adapters.langflow_client import LangflowClient

        client = LangflowClient()
        if client.api_token:
            workflow = client.run_inheritance_agent(
                json.dumps(req.model_dump(), ensure_ascii=False)
            )
            candidate = json.loads(workflow.get("text") or "")
            parsed = InheritanceCalculationResult.model_validate(candidate)
            distributed = sum(share.net_amount_mad for share in parsed.heir_shares)
            if parsed.is_valid and abs(distributed - parsed.net_estate) <= 0.01:
                return parsed
            logger.warning("Agentic inheritance workflow returned an unreconciled calculation")
    except Exception:
        logger.warning("Agentic inheritance workflow failed; using deterministic calculator", exc_info=True)

    result = calculate_inheritance(
        deceased_gender=req.deceased_gender,
        total_assets=req.total_assets,
        debts=req.debts,
        num_wives_married=req.num_wives_married,
        num_wives_divorced=req.num_wives_divorced,
        num_sons=req.num_sons,
        num_daughters=req.num_daughters,
        has_father=req.has_father,
        has_mother=req.has_mother,
        has_surviving_husband=req.has_surviving_husband,
        language=req.language,
    )
    return result
