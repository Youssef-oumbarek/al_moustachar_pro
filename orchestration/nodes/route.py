"""Routing and supervisor node for AL-MOUSTACHAR orchestration."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from orchestration.state import IntentType, SelectedAgent, WorkflowState

INTENT_TO_AGENT: Dict[str, str] = {
    IntentType.LEGAL_QUESTION.value: SelectedAgent.LEGAL_AGENT.value,
    IntentType.DOCUMENT_ANALYSIS.value: SelectedAgent.DOCUMENT_AGENT.value,
    IntentType.INHERITANCE_CALCULATION.value: SelectedAgent.INHERITANCE_CALCULATOR.value,
}

ROUTABLE_NODES: List[str] = [
    SelectedAgent.LEGAL_AGENT.value,
    SelectedAgent.DOCUMENT_AGENT.value,
    SelectedAgent.INHERITANCE_CALCULATOR.value,
    SelectedAgent.FALLBACK.value,
]


def select_node_for_intent(intent: Optional[str]) -> str:
    """Centralized deterministic Supervisor decision."""
    return INTENT_TO_AGENT.get(intent, SelectedAgent.FALLBACK.value)


def route_node(state: WorkflowState) -> Dict[str, Any]:
    """Supervisor/Router: read the intent, select the agent, record it."""
    return {"selected_agent": select_node_for_intent(state.intent)}


def conditional_route(state: WorkflowState) -> str:
    """Conditional-edge evaluation function."""
    return state.selected_agent or select_node_for_intent(state.intent)
