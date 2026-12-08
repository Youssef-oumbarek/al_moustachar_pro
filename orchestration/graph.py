"""Main LangGraph workflow for AL-MOUSTACHAR.

Owner: Youssef Oumbarek (Technical Lead & LangGraph Engineer).

Architecture:
- Modular nodes imported from ``orchestration.nodes``
- Supervisor & conditional routing to specialized agent branches
- Strict validation, explicit non-fabrication of sources, and branch-aware abstention
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from langgraph.graph import END, START, StateGraph

from orchestration.nodes import (
    ABSTENTION_AR,
    ABSTENTION_FR,
    DOCUMENT_UNAVAILABLE_AR,
    DOCUMENT_UNAVAILABLE_FR,
    ERROR_CODE_AGENT_FAILED,
    ERROR_CODE_INHERITANCE_NOT_AVAILABLE,
    ERROR_CODE_MISSING_ANSWER,
    FALLBACK_REFORMULATE_AR,
    FALLBACK_REFORMULATE_FR,
    INTENT_TO_AGENT,
    MOCK_DOCUMENT_ANSWER_FR,
    MOCK_ERROR_MARKER,
    MOCK_TEST_ANSWER_FR,
    ROUTABLE_NODES,
    AgentExecutionError,
    analyze_node,
    conditional_route,
    detect_intent,
    detect_language,
    document_agent_node,
    fallback_node,
    inheritance_node,
    legal_agent_node,
    mock_agent_call,
    mock_document_agent_call,
    no_evidence_message,
    route_node,
    run_simulated_agent,
    select_node_for_intent,
    validate_node,
)
from orchestration.state import (
    MAX_ITERATIONS,
    WorkflowState,
)

# Aliases for backward compatibility with private helpers previously in graph.py
_mock_agent_call = mock_agent_call
_mock_document_agent_call = mock_document_agent_call
_run_simulated_agent = run_simulated_agent
_no_evidence_message = no_evidence_message
_conditional_route = conditional_route


def build_graph() -> StateGraph:
    """Build (without compiling) the AL-MOUSTACHAR conditional-routing workflow graph."""
    graph = StateGraph(WorkflowState)
    graph.add_node("analyze", analyze_node)
    graph.add_node("route", route_node)
    graph.add_node("legal_agent", legal_agent_node)
    graph.add_node("document_agent", document_agent_node)
    graph.add_node("inheritance_calculator", inheritance_node)
    graph.add_node("fallback", fallback_node)
    graph.add_node("validate", validate_node)

    graph.add_edge(START, "analyze")
    graph.add_edge("analyze", "route")

    # Conditional routing driven by Supervisor
    graph.add_conditional_edges(
        "route",
        conditional_route,
        {node: node for node in ROUTABLE_NODES},
    )

    # Every branch converges on the validate gate
    for node in ROUTABLE_NODES:
        graph.add_edge(node, "validate")

    graph.add_edge("validate", END)
    return graph


def compile_workflow():
    """Compile the main workflow into a runnable LangGraph application."""
    return build_graph().compile()


def run_workflow(question: str) -> WorkflowState:
    """Invoke the workflow and return the final state validated by Pydantic."""
    app = compile_workflow()
    final = app.invoke({"question": question})
    if isinstance(final, WorkflowState):
        return final
    return WorkflowState.model_validate(final)


__all__ = [
    "build_graph",
    "compile_workflow",
    "run_workflow",
    "analyze_node",
    "route_node",
    "legal_agent_node",
    "document_agent_node",
    "inheritance_node",
    "fallback_node",
    "validate_node",
    "detect_language",
    "detect_intent",
    "select_node_for_intent",
    "conditional_route",
    "no_evidence_message",
    "INTENT_TO_AGENT",
    "ROUTABLE_NODES",
    "MOCK_ERROR_MARKER",
    "ERROR_CODE_AGENT_FAILED",
    "ERROR_CODE_MISSING_ANSWER",
    "ERROR_CODE_INHERITANCE_NOT_AVAILABLE",
    "ABSTENTION_FR",
    "ABSTENTION_AR",
    "DOCUMENT_UNAVAILABLE_FR",
    "DOCUMENT_UNAVAILABLE_AR",
    "FALLBACK_REFORMULATE_FR",
    "FALLBACK_REFORMULATE_AR",
    "MOCK_TEST_ANSWER_FR",
    "MOCK_DOCUMENT_ANSWER_FR",
    "AgentExecutionError",
    "MAX_ITERATIONS",
]
