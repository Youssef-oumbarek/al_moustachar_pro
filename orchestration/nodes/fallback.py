"""Fallback node for AL-MOUSTACHAR orchestration."""

from __future__ import annotations

import logging
from typing import Any, Dict
from orchestration.state import AgentStatus, SelectedAgent, WorkflowState, WorkflowStatus

FALLBACK_REFORMULATE_FR = (
    "Je n'ai pas reconnu votre demande. Le système peut traiter : les questions "
    "juridiques, l'analyse de documents et le calcul de succession. "
    "Pourriez-vous reformuler votre question ? "
    "(Ce système fournit une orientation juridique générale et ne remplace pas "
    "l'avis d'un professionnel assermenté.)"
)
FALLBACK_REFORMULATE_AR = (
    "لم أتمكن من التعرف على طلبك. يمكن للنظام معالجة: الأسئلة القانونية، "
    "وتحليل الوثائق، وحساب الميراث. "
    "هل يمكنك إعادة صياغة سؤالك؟ "
    "(يوفر هذا النظام توجهاً قانونياً عاماً ولا يُعوّض استشارة مهني مختص.)"
)
logger = logging.getLogger(__name__)


def fallback_node(state: WorkflowState) -> Dict[str, Any]:
    """Handles unknown intents: reformulation request + explicit system limits."""
    message = (
        FALLBACK_REFORMULATE_AR if state.language == "ar" else FALLBACK_REFORMULATE_FR
    )
    context_data = getattr(state, "context", None)
    if isinstance(context_data, dict) and context_data.get("use_agentic"):
        try:
            from orchestration.adapters.langflow_client import LangflowClient

            client = LangflowClient()
            if client.api_token:
                response = client.run_fallback_agent(
                    question=state.question, session_id=state.session_id
                )
                external_answer = (response.get("text") or "").strip()
                if external_answer:
                    message = external_answer
            else:
                logger.warning("Agentic fallback workflow has no configured API token; using local response")
        except Exception:
            logger.warning("Agentic fallback workflow failed; using local response", exc_info=True)
    result = {
        "agent": SelectedAgent.FALLBACK.value,
        "status": AgentStatus.COMPLETED.value,
        "answer": message,
        "sources": [],
        "confidence": 0.0,
        "error": None,
    }
    return {
        "agent_result": result,
        "status": WorkflowStatus.PROCESSING.value,
    }
