"""Main LangGraph workflow skeleton — Task 1 / Phase J2.

Owner: Youssef Oumbarek (Technical Lead & LangGraph Engineer).

Flow (minimal executable graph, as required by the J2 milestone):

    START -> analyze -> route -> mock_agent -> validate -> END

Scope of J2 (deliberately minimal):
- `analyze`      : deterministic Perception (language + intent detection, no LLM).
- `route`        : Supervisor/Router preparation (maps intent -> selected_agent,
                   no real agent is called yet).
- `mock_agent`   : simulated agent honoring the provisional agent contract
                   (status + answer). Produces a clearly marked TEST answer and
                   NEVER fabricates legal sources.
- `validate`     : Observation / consistency checks. An answer without sources
                   is never presented as verified legal information — the
                   workflow ends with an explicit abstention instead.

Explicitly out of scope for J2 (requires prior approval):
- real Legal / Document agents (Younes / Amal ownership),
- conditional routing edges (J3), agent adapters (J4),
- bounded reflection loop and full HITL interrupts (J5).

Error handling: a mock failure is caught inside the node, recorded as a
structured ErrorEntry (code AGENT_FAILED) and mapped to status `failed`.
The graph never crashes on agent errors (requirement F-10).
"""

from __future__ import annotations

import re
from typing import Any, Dict

from langgraph.graph import END, START, StateGraph

from orchestration.state import (
    MAX_ITERATIONS,  # noqa: F401  (loop constants documented for J5 usage)
    ErrorEntry,
    IntentType,
    SelectedAgent,
    WorkflowState,
    WorkflowStatus,
)

# --------------------------------------------------------------------------
# Deterministic detection helpers (Perception — no LLM at this stage)
# --------------------------------------------------------------------------

#: Arabic block (plus Arabic Presentation Forms) used for language detection.
_ARABIC_SCRIPT_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F]")

#: Deliberately minimal keyword table. Intent classification here is a
#: deterministic placeholder for J2; the Supervisor will take over in J3
#: and may use LLM reasoning only for ambiguous cases.
_INTENT_KEYWORDS: Dict[str, tuple] = {
    "inheritance_calculation": (
        "héritage", "heritage", "succession", "partage",
        "ميراث", "ورثة", "تركة", "تقاسم",
    ),
    "document_analysis": (
        "document", "attestation", "pdf", "scan", "ocr",
        "وثيقة", "تحليل وثيقة", "مستخرج",
    ),
}


def detect_language(question: str) -> str:
    """Deterministic language detection: Arabic script -> 'ar', otherwise 'fr'."""
    if _ARABIC_SCRIPT_RE.search(question):
        return "ar"
    return "fr"


def detect_intent(question: str) -> str:
    """Deterministic intent detection by keyword matching.

    Default is ``legal_question``: at this stage any non-document,
    non-inheritance request is treated as a legal consultation.
    """
    normalized = question.lower()
    for intent, keywords in _INTENT_KEYWORDS.items():
        if any(keyword in normalized or keyword in question for keyword in keywords):
            return intent
    return "legal_question"


# --------------------------------------------------------------------------
# Mock agent (temporary placeholder — replaced by adapters in J4)
# --------------------------------------------------------------------------

#: Test hook: a question containing this marker makes the mock agent fail.
#: Documented, deterministic, used only by tests — never a real behavior.
MOCK_ERROR_MARKER = "[simulate_agent_error]"

#: Codes of structured errors emitted by this module.
ERROR_CODE_AGENT_FAILED = "AGENT_FAILED"
ERROR_CODE_INVALID_QUESTION = "INVALID_QUESTION"

#: Explicit abstention texts (F-03/F-04: never present an answer without
#: sources as verified legal information).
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

#: Clearly-marked fictive test answer produced by the mock agent.
MOCK_TEST_ANSWER_FR = (
    "[RÉPONSE DE TEST FICTIVE — mock_agent] Ceci n'est pas une réponse "
    "juridique réelle ni un contenu légal authentique."
)


class AgentExecutionError(RuntimeError):
    """Simulated agent failure raised by the mock agent on demand."""


def _mock_agent_call(question: str) -> Dict[str, Any]:
    """Provisional agent contract (will be replaced by adapters in J4).

    Output follows the provisional contract agreed with Younes/Amal:
    ``agent, status, answer, sources, confidence, error``.
    Sources are intentionally left empty: the mock NEVER fabricates them.
    """
    if MOCK_ERROR_MARKER in question:
        raise AgentExecutionError("Simulated agent failure (mock test hook).")

    return {
        "agent": "mock_agent",
        "status": "completed",
        "answer": MOCK_TEST_ANSWER_FR,
        "sources": [],  # no fabricated legal sources
        "confidence": 0.0,
        "error": None,
    }


# --------------------------------------------------------------------------
# Graph nodes (independent and individually testable)
# --------------------------------------------------------------------------


def analyze_node(state: WorkflowState) -> Dict[str, Any]:
    """Perception: validate the question, detect language and initial intent.

    Deterministic only (J2). Never produces legal content.
    """
    question = (state.question or "").strip()
    if not question:
        # Defensive re-check: WorkflowState already rejects blank questions,
        # but a node must stay independently safe (F-10).
        raise ValueError("analyze_node: question must not be blank")

    return {
        "language": detect_language(question),
        "intent": detect_intent(question),
    }


def route_node(state: WorkflowState) -> Dict[str, Any]:
    """Supervisor/Router preparation: map intent -> selected agent.

    No real agent is called. Conditional edges and the fallback route are
    added in J3; for now every intent goes to the mock agent node.
    """
    intent = state.intent

    if intent == IntentType.DOCUMENT_ANALYSIS.value:
        selected = SelectedAgent.DOCUMENT_AGENT.value
    elif intent == IntentType.INHERITANCE_CALCULATION.value:
        selected = SelectedAgent.INHERITANCE_CALCULATOR.value
    elif intent == IntentType.LEGAL_QUESTION.value:
        selected = SelectedAgent.LEGAL_AGENT.value
    else:
        # J2: unknown intents still go through the mock path; the real
        # fallback node arrives in J3.
        selected = SelectedAgent.FALLBACK.value

    return {"selected_agent": selected}


def mock_agent_node(state: WorkflowState) -> Dict[str, Any]:
    """Simulated agent execution with explicit, controlled error handling.

    Failure case: the exception is caught, logged as a structured
    ErrorEntry and mapped to ``status=failed`` — the graph must never
    crash on an agent error (F-10).
    """
    try:
        result = _mock_agent_call(state.question)
    except AgentExecutionError as exc:
        entry = ErrorEntry(
            code=ERROR_CODE_AGENT_FAILED,
            message=str(exc),
            node="mock_agent_node",
        )
        failed_result = {
            "agent": "mock_agent",
            "status": "failed",
            "answer": None,
            "sources": [],
            "confidence": 0.0,
            "error": exc.__class__.__name__,
        }
        return {
            "agent_result": failed_result,
            "errors": [*state.errors, entry],
            "status": WorkflowStatus.FAILED.value,
        }

    return {
        "agent_result": result,
        "status": WorkflowStatus.PROCESSING.value,
    }


def validate_node(state: WorkflowState) -> Dict[str, Any]:
    """Observation and consistency checks before finalization.

    Rules enforced here:
    - an agent failure keeps ``status=failed`` with no final answer;
    - a missing or blank answer is a failure;
    - an answer WITHOUT sources is never presented as verified legal
      information: the workflow ends with an explicit abstention text
      (F-03/F-04) while the workflow itself completes cleanly.
    """
    result = state.agent_result or {}
    agent_status = result.get("status")
    answer = result.get("answer")

    # Case 1: controlled agent failure -> propagate failure, no answer.
    if agent_status != "completed":
        return {
            "final_answer": None,
            "status": WorkflowStatus.FAILED.value,
        }

    # Case 2: completed but no usable answer -> failure.
    if not answer or not str(answer).strip():
        entry = ErrorEntry(
            code="MISSING_ANSWER",
            message="Agent completed without providing an answer.",
            node="validate_node",
        )
        return {
            "final_answer": None,
            "errors": [*state.errors, entry],
            "status": WorkflowStatus.FAILED.value,
        }

    # Case 3: answer without traceable sources -> explicit abstention.
    # The answer is discarded from final_answer: it must never be presented
    # as verified legal information.
    if not state.sources:
        abstention = ABSTENTION_AR if state.language == "ar" else ABSTENTION_FR
        return {
            "final_answer": abstention,
            "status": WorkflowStatus.COMPLETED.value,
        }

    # Case 4: answer with sources (future behavior once agents supply them).
    return {
        "final_answer": str(answer),
        "status": WorkflowStatus.COMPLETED.value,
    }


# --------------------------------------------------------------------------
# Graph assembly
# --------------------------------------------------------------------------


def build_graph():
    """Build (without compiling) the minimal J2 workflow graph."""
    graph = StateGraph(WorkflowState)
    graph.add_node("analyze", analyze_node)
    graph.add_node("route", route_node)
    graph.add_node("mock_agent", mock_agent_node)
    graph.add_node("validate", validate_node)

    graph.add_edge(START, "analyze")
    graph.add_edge("analyze", "route")
    graph.add_edge("route", "mock_agent")
    graph.add_edge("mock_agent", "validate")
    graph.add_edge("validate", END)
    return graph


def compile_workflow():
    """Compile the main workflow. Single entry point used by FastAPI later."""
    return build_graph().compile()


def run_workflow(question: str) -> WorkflowState:
    """Invoke the workflow and return the final state re-validated by Pydantic.

    Re-validation after invoke guards the LangGraph <-> Pydantic interop:
    whatever LangGraph returns is coerced back into a strict WorkflowState.
    """
    app = compile_workflow()
    final = app.invoke({"question": question})
    if isinstance(final, WorkflowState):
        return final
    return WorkflowState.model_validate(final)
