"""Validation and quality gate node for AL-MOUSTACHAR orchestration."""

from __future__ import annotations

from typing import Any, Dict, Optional
from orchestration.state import (
    AgentStatus,
    ErrorEntry,
    SelectedAgent,
    WorkflowState,
    WorkflowStatus,
)

ERROR_CODE_MISSING_ANSWER = "MISSING_ANSWER"

ABSTENTION_FR = (
    "Aucune source juridique vérifiable n'a été retrouvée pour cette question. "
    "Je ne peux donc pas fournir d'information juridique fondée. "
    "Cette réponse n'est pas une information juridique vérifiée et ne remplace "
    "pas l'avis d'un professionnel assermenté."
)
ABSTENTION_AR = (
    "لم يتم العثور على أي مصدر قانوني يمكن التحقق منه بخصوص هذا السؤال. "
    "لذلك لا يمكنني تقديم معلومة قانونية مسندة. "
    "هذه الإجابة ليست معلومة قانونية موثقة ولا تُعوّض استشارة مهني مختص."
)

DOCUMENT_UNAVAILABLE_FR = (
    "L'analyse de documents n'est pas encore disponible dans cette version "
    "(aucun OCR n'a été effectué, aucun contenu n'a été extrait ou inventé). "
    "Cette réponse n'est pas une information juridique vérifiée et ne remplace "
    "pas l'avis d'un professionnel assermenté."
)
DOCUMENT_UNAVAILABLE_AR = (
    "تحليل الوثائق غير متوفر بعد في هذه النسخة "
    "(لم يتم تنفيذ أي استخراج نصي، ولم يُستخرج أو يُختلَق أي محتوى). "
    "هذه الإجابة ليست معلومة قانونية موثقة ولا تُعوّض استشارة مهني مختص."
)


def no_evidence_message(language: Optional[str], selected_agent: Optional[str]) -> str:
    """Branch-aware abstention text when no traceable source exists."""
    if selected_agent == SelectedAgent.DOCUMENT_AGENT.value:
        return DOCUMENT_UNAVAILABLE_AR if language == "ar" else DOCUMENT_UNAVAILABLE_FR
    return ABSTENTION_AR if language == "ar" else ABSTENTION_FR


def validate_node(state: WorkflowState) -> Dict[str, Any]:
    """Observation and consistency checks before finalization.

    Enforces:
    - Failed agents propagate status=failed
    - Completed agents without answer trigger MISSING_ANSWER error
    - Fallback message is exposed as a service response
    - Answers without sources trigger explicit branch-aware abstention
    """
    result = state.agent_result or {}
    agent_status = result.get("status")
    answer = result.get("answer")

    if agent_status != AgentStatus.COMPLETED.value:
        return {
            "final_answer": None,
            "status": WorkflowStatus.FAILED.value,
        }

    if not answer or not str(answer).strip():
        entry = ErrorEntry(
            code=ERROR_CODE_MISSING_ANSWER,
            message="Agent completed without providing an answer.",
            node="validate",
        )
        return {
            "final_answer": None,
            "errors": [*state.errors, entry],
            "status": WorkflowStatus.FAILED.value,
        }

    if state.selected_agent == SelectedAgent.FALLBACK.value:
        return {
            "final_answer": str(answer),
            "status": WorkflowStatus.COMPLETED.value,
        }

    if not state.sources:
        return {
            "final_answer": no_evidence_message(state.language, state.selected_agent),
            "status": WorkflowStatus.COMPLETED.value,
        }

    return {
        "final_answer": str(answer),
        "status": WorkflowStatus.COMPLETED.value,
    }
