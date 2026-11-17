"""Main LangGraph workflow — Task 2 / Phase J3: Supervisor & conditional routing.

Owner: Youssef Oumbarek (Technical Lead & LangGraph Engineer).

Flow (conditional routing graph):

    START -> analyze -> route -+-> legal_agent ----------+
                               +-> document_agent -------+
                               +-> inheritance_calculator +-> validate -> END
                               +-> fallback -------------+

J3 scope:
- `analyze`   : deterministic Perception (language + intent detection, no LLM).
- `route`     : Supervisor/Router — centralized, deterministic, testable routing
                function; the selected node is recorded in the state
                (`selected_agent`). Unknown intents are refused and sent to
                `fallback`.
- `legal_agent` / `document_agent` : simulated agents honoring the provisional
                contracts (Younes / Amal). They NEVER fabricate legal sources
                and never perform real OCR.
- `inheritance_calculator` : controlled placeholder — verifies that required
                data is available and that rules are validated. Neither is true
                yet, so it always ends in a controlled failure
                (INHERITANCE_RULES_NOT_VALIDATED). No shares are ever computed.
- `fallback`  : handles unknown intents with a clear reformulation request and
                an explicit statement of system limits. No legal content.
- `validate`  : Observation — an answer without traceable sources is never
                presented as verified legal information (explicit abstention).

J2 compatibility notes:
- The former single `mock_agent` node was split into the four branch nodes
  above; the shared simulated-agent executor (`_run_simulated_agent`) and the
  marked fictive answer (MOCK_TEST_ANSWER_FR) are kept unchanged.
- Three J2 test assertions were updated to the new node names (documented in
  the delivery report); no J2 test was deleted.

Explicitly out of scope for J3 (requires prior approval):
- real agents (Younes / Amal), RAG, real inheritance rules,
- agent adapters with timeouts (J4),
- bounded reflection loop and HITL interrupts (J5).
"""

from __future__ import annotations

import re
from typing import Any, Callable, Dict, List, Optional

from langgraph.graph import END, START, StateGraph

from orchestration.state import (
    MAX_ITERATIONS,  # noqa: F401  (loop constants reserved for J5 usage)
    AgentStatus,
    ErrorEntry,
    IntentType,
    SelectedAgent,
    WorkflowState,
    WorkflowStatus,
)

# --------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------

#: Test hook: a question containing this marker makes the simulated agents
#: fail. Documented, deterministic, used only by tests — never a real behavior.
MOCK_ERROR_MARKER = "[simulate_agent_error]"

#: Structured error codes emitted by this module.
ERROR_CODE_AGENT_FAILED = "AGENT_FAILED"
ERROR_CODE_INVALID_QUESTION = "INVALID_QUESTION"
ERROR_CODE_MISSING_ANSWER = "MISSING_ANSWER"
ERROR_CODE_INHERITANCE_NOT_AVAILABLE = "INHERITANCE_RULES_NOT_VALIDATED"

# --------------------------------------------------------------------------
# Explicit non-legal texts (F-03/F-04/F-11: never present unverified content
# as verified legal information; always include the legal disclaimer).
# --------------------------------------------------------------------------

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

#: Clearly-marked fictive test answer produced by the simulated legal agent.
MOCK_TEST_ANSWER_FR = (
    "[RÉPONSE DE TEST FICTIVE — mock_agent] Ceci n'est pas une réponse "
    "juridique réelle ni un contenu légal authentique."
)

#: Clearly-marked fictive test answer produced by the simulated document agent.
MOCK_DOCUMENT_ANSWER_FR = (
    "[RÉPONSE DE TEST FICTIVE — document_agent] Aucun OCR n'a été effectué ; "
    "ceci n'est ni un texte extrait ni un contenu de document authentique."
)


class AgentExecutionError(RuntimeError):
    """Simulated agent failure raised by the mock agents on demand."""


# --------------------------------------------------------------------------
# Deterministic detection helpers (Perception — no LLM at this stage)
# --------------------------------------------------------------------------

#: Arabic block (plus Arabic Presentation Forms) used for language detection.
_ARABIC_SCRIPT_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F]")

#: Any letter (Latin incl. accents, or Arabic). A question without any letter
#: (pure digits/symbols) cannot carry a legal intent -> routed to fallback.
_HAS_LETTERS_RE = re.compile(r"[A-Za-zÀ-ÿ\u0600-\u06FF]")

#: Deliberately minimal keyword table. Intent classification here is a
#: deterministic placeholder; the real Supervisor decision logic is
#: `select_node_for_intent` below (also deterministic in J3).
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

    Rules:
    - a question without any letter (pure digits/symbols) -> ``unknown``;
    - keyword match on inheritance/document -> the matching intent;
    - otherwise default ``legal_question``: any non-document,
      non-inheritance request is treated as a legal consultation.
    """
    if not _HAS_LETTERS_RE.search(question):
        return IntentType.UNKNOWN.value

    normalized = question.lower()
    for intent, keywords in _INTENT_KEYWORDS.items():
        if any(keyword in normalized or keyword in question for keyword in keywords):
            return intent
    return "legal_question"


# --------------------------------------------------------------------------
# Supervisor / Router — centralized deterministic routing
# --------------------------------------------------------------------------

#: Single source of truth: intent -> selected agent. Graph node ids are
#: deliberately identical to the SelectedAgent values (1:1 mapping, no
#: translation table needed between the state and the graph topology).
INTENT_TO_AGENT: Dict[str, str] = {
    IntentType.LEGAL_QUESTION.value: SelectedAgent.LEGAL_AGENT.value,
    IntentType.DOCUMENT_ANALYSIS.value: SelectedAgent.DOCUMENT_AGENT.value,
    IntentType.INHERITANCE_CALCULATION.value: SelectedAgent.INHERITANCE_CALCULATOR.value,
}

#: All possible routing targets (used by the conditional edges map).
ROUTABLE_NODES: List[str] = [
    SelectedAgent.LEGAL_AGENT.value,
    SelectedAgent.DOCUMENT_AGENT.value,
    SelectedAgent.INHERITANCE_CALCULATOR.value,
    SelectedAgent.FALLBACK.value,
]


def select_node_for_intent(intent: Optional[str]) -> str:
    """Centralized, deterministic Supervisor decision (independently testable).

    Unknown / missing / unrecognized intents are REFUSED and routed to the
    ``fallback`` node. No ambiguity is possible: the mapping is single-valued
    and no LLM is involved.
    """
    return INTENT_TO_AGENT.get(intent, SelectedAgent.FALLBACK.value)


def _conditional_route(state: WorkflowState) -> str:
    """Conditional-edge function: reads the decision recorded by `route`."""
    return state.selected_agent or select_node_for_intent(state.intent)


# --------------------------------------------------------------------------
# Simulated agent infrastructure (temporary placeholders — adapters in J4)
# --------------------------------------------------------------------------


def _mock_agent_call(question: str, agent_name: str) -> Dict[str, Any]:
    """Simulated agent execution honoring the provisional agent contract.

    Output shape (provisional contract agreed with Younes/Amal):
    ``agent, status, answer, sources, confidence, error``.
    Sources are intentionally left empty: the mocks NEVER fabricate them.
    """
    if MOCK_ERROR_MARKER in question:
        raise AgentExecutionError("Simulated agent failure (mock test hook).")

    answer = MOCK_TEST_ANSWER_FR if agent_name == "legal_agent" else MOCK_DOCUMENT_ANSWER_FR
    return {
        "agent": agent_name,
        "status": AgentStatus.COMPLETED.value,
        "answer": answer,
        "sources": [],  # no fabricated legal sources
        "confidence": 0.0,
        "error": None,
    }


def _mock_document_agent_call(state: WorkflowState) -> Dict[str, Any]:
    """Simulated Document Agent (Amal contract). No OCR, no invented content."""
    if MOCK_ERROR_MARKER in state.question:
        raise AgentExecutionError("Simulated document agent failure (mock test hook).")

    result = _mock_agent_call(state.question, agent_name="document_agent")
    result.update(
        {
            "task": "placeholder_analysis",
            # No OCR performed: no extracted text, nothing invented.
            "extracted_text": None,
            "analysis": MOCK_DOCUMENT_ANSWER_FR,
            # Document contract field (provisional): review not required for a
            # placeholder that produces no legal content.
            "requires_human_review": False,
        }
    )
    return result


def _run_simulated_agent(
    state: WorkflowState,
    *,
    agent_name: str,
    node_name: str,
    producer: Callable[[WorkflowState], Dict[str, Any]],
) -> Dict[str, Any]:
    """Shared agent executor with explicit, controlled error handling.

    Failure case: the exception is caught, logged as a structured ErrorEntry
    and mapped to ``status=failed`` — the graph must never crash on an agent
    error (F-10).
    """
    try:
        result = producer(state)
    except AgentExecutionError as exc:
        entry = ErrorEntry(
            code=ERROR_CODE_AGENT_FAILED,
            message=str(exc),
            node=node_name,
        )
        failed_result = {
            "agent": agent_name,
            "status": AgentStatus.FAILED.value,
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


# --------------------------------------------------------------------------
# Graph nodes (independent and individually testable)
# --------------------------------------------------------------------------


def analyze_node(state: WorkflowState) -> Dict[str, Any]:
    """Perception: validate the question, detect language and initial intent.

    Deterministic only (J3). Never produces legal content.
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
    """Supervisor/Router: read the intent, select the node, record it.

    The decision comes exclusively from `select_node_for_intent`
    (deterministic, no LLM, no ambiguous route). Unknown intents are refused
    and sent to fallback.
    """
    return {"selected_agent": select_node_for_intent(state.intent)}


def legal_agent_node(state: WorkflowState) -> Dict[str, Any]:
    """Simulated Legal Agent (Younes contract). Never invents legal sources."""
    return _run_simulated_agent(
        state,
        agent_name=SelectedAgent.LEGAL_AGENT.value,
        node_name=SelectedAgent.LEGAL_AGENT.value,
        producer=lambda s: _mock_agent_call(s.question, agent_name=SelectedAgent.LEGAL_AGENT.value),
    )


def document_agent_node(state: WorkflowState) -> Dict[str, Any]:
    """Simulated Document Agent (Amal contract). No OCR, no invented content."""
    return _run_simulated_agent(
        state,
        agent_name=SelectedAgent.DOCUMENT_AGENT.value,
        node_name=SelectedAgent.DOCUMENT_AGENT.value,
        producer=_mock_document_agent_call,
    )


def inheritance_node(state: WorkflowState) -> Dict[str, Any]:
    """Controlled placeholder for the inheritance calculator.

    Refuses to compute: the required structured data (heirs, estate) is not
    part of WorkflowState yet, and the legal rules are not expert-validated.
    Returns a controlled failure — never computed shares, never invented
    rules.
    """
    if MOCK_ERROR_MARKER in state.question:
        # Reuse the shared controlled-failure path for the simulated crash.
        return _run_simulated_agent(
            state,
            agent_name=SelectedAgent.INHERITANCE_CALCULATOR.value,
            node_name=SelectedAgent.INHERITANCE_CALCULATOR.value,
            producer=lambda s: (_ for _ in ()).throw(
                AgentExecutionError("Simulated inheritance calculator failure (mock test hook).")
            ),
        )

    entry = ErrorEntry(
        code=ERROR_CODE_INHERITANCE_NOT_AVAILABLE,
        message=(
            "Inheritance calculation cannot be performed: required heir/estate "
            "data is not available in the workflow state and the legal rules "
            "are not validated yet."
        ),
        node=SelectedAgent.INHERITANCE_CALCULATOR.value,
    )
    failed_result = {
        "agent": SelectedAgent.INHERITANCE_CALCULATOR.value,
        "status": AgentStatus.FAILED.value,
        "answer": None,
        "sources": [],
        "confidence": 0.0,
        "error": ERROR_CODE_INHERITANCE_NOT_AVAILABLE,
    }
    return {
        "agent_result": failed_result,
        "errors": [*state.errors, entry],
        "status": WorkflowStatus.FAILED.value,
    }


def fallback_node(state: WorkflowState) -> Dict[str, Any]:
    """Handles unknown intents: reformulation request + explicit system limits.

    Produces a clearly non-legal service message — never legal content,
    never fabricated sources.
    """
    message = (
        FALLBACK_REFORMULATE_AR if state.language == "ar" else FALLBACK_REFORMULATE_FR
    )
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


def _no_evidence_message(language: Optional[str], selected_agent: Optional[str]) -> str:
    """Branch-aware abstention text when no traceable source exists."""
    if selected_agent == SelectedAgent.DOCUMENT_AGENT.value:
        return DOCUMENT_UNAVAILABLE_AR if language == "ar" else DOCUMENT_UNAVAILABLE_FR
    return ABSTENTION_AR if language == "ar" else ABSTENTION_FR


def validate_node(state: WorkflowState) -> Dict[str, Any]:
    """Observation and consistency checks before finalization.

    Rules enforced here:
    - an agent failure keeps ``status=failed`` with no final answer;
    - a missing or blank answer is a failure;
    - an answer WITHOUT traceable sources is never presented as verified legal
      information: the workflow ends with an explicit, branch-aware abstention
      text (F-03/F-04) while the workflow itself completes cleanly;
    - the fallback service message (reformulation request) is not legal
      information and is exposed as-is.
    """
    result = state.agent_result or {}
    agent_status = result.get("status")
    answer = result.get("answer")

    # Case 1: controlled agent failure -> propagate failure, no answer.
    if agent_status != AgentStatus.COMPLETED.value:
        return {
            "final_answer": None,
            "status": WorkflowStatus.FAILED.value,
        }

    # Case 2: completed but no usable answer -> failure.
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

    # Case 3: fallback service message -> exposed as-is (not legal info).
    if state.selected_agent == SelectedAgent.FALLBACK.value:
        return {
            "final_answer": str(answer),
            "status": WorkflowStatus.COMPLETED.value,
        }

    # Case 4: answer without traceable sources -> explicit abstention.
    if not state.sources:
        return {
            "final_answer": _no_evidence_message(state.language, state.selected_agent),
            "status": WorkflowStatus.COMPLETED.value,
        }

    # Case 5: answer with sources (future behavior once agents supply them).
    return {
        "final_answer": str(answer),
        "status": WorkflowStatus.COMPLETED.value,
    }


# --------------------------------------------------------------------------
# Graph assembly
# --------------------------------------------------------------------------


def build_graph():
    """Build (without compiling) the J3 conditional-routing workflow graph."""
    graph = StateGraph(WorkflowState)
    graph.add_node("analyze", analyze_node)
    graph.add_node("route", route_node)
    graph.add_node(SelectedAgent.LEGAL_AGENT.value, legal_agent_node)
    graph.add_node(SelectedAgent.DOCUMENT_AGENT.value, document_agent_node)
    graph.add_node(SelectedAgent.INHERITANCE_CALCULATOR.value, inheritance_node)
    graph.add_node(SelectedAgent.FALLBACK.value, fallback_node)
    graph.add_node("validate", validate_node)

    graph.add_edge(START, "analyze")
    graph.add_edge("analyze", "route")

    # Conditional routing: the decision recorded in `selected_agent` by the
    # route node drives the branch (deterministic, single-valued).
    graph.add_conditional_edges(
        "route",
        _conditional_route,
        {node: node for node in ROUTABLE_NODES},
    )

    # Every branch converges on the validate node.
    for node in ROUTABLE_NODES:
        graph.add_edge(node, "validate")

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
