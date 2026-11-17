"""Tests for the minimal LangGraph workflow (Task 1 / Phase J2).

Scope:
1. graph compiles correctly
2. a French question traverses the graph
3. an Arabic question traverses the graph
4. final state is correctly populated
5. an empty question is rejected
6. a mock error is controlled (no crash, structured error, failed status)
7. an answer without sources never becomes verified legal information

All tests are deterministic and call no external API.
"""

import pytest
from pydantic import ValidationError

from orchestration.graph import (
    ABSTENTION_AR,
    ABSTENTION_FR,
    DOCUMENT_UNAVAILABLE_AR,
    DOCUMENT_UNAVAILABLE_FR,
    ERROR_CODE_AGENT_FAILED,
    ERROR_CODE_INHERITANCE_NOT_AVAILABLE,
    FALLBACK_REFORMULATE_AR,
    FALLBACK_REFORMULATE_FR,
    MOCK_TEST_ANSWER_FR,
    analyze_node,
    build_graph,
    compile_workflow,
    detect_intent,
    detect_language,
    fallback_node,
    route_node,
    run_workflow,
    select_node_for_intent,
    validate_node,
)
from orchestration.state import (
    ErrorEntry,
    IntentType,
    SelectedAgent,
    WorkflowState,
    WorkflowStatus,
)

FRENCH_QUESTION = "Quels sont les droits du tuteur légal ?"
ARABIC_QUESTION = "ما هي أحكام الحضانة في القانون المغربي؟"


# ---------------------------------------------------------------------------
# Helper nodes tests (deterministic detection)
# ---------------------------------------------------------------------------


def test_detect_language_arabic_script():
    assert detect_language(ARABIC_QUESTION) == "ar"


def test_detect_language_french_default():
    assert detect_language(FRENCH_QUESTION) == "fr"


def test_detect_intent_keywords_are_deterministic():
    assert detect_intent("Comment se fait le partage de l'héritage ?") == "inheritance_calculation"
    assert detect_intent("Analyse ce document PDF") == "document_analysis"
    assert detect_intent("Quels sont les droits du tuteur ?") == "legal_question"


def test_analyze_node_populates_language_and_intent():
    state = WorkflowState(question=FRENCH_QUESTION)
    updates = analyze_node(state)
    assert updates["language"] == "fr"
    assert updates["intent"] == "legal_question"


def test_analyze_node_rejects_blank_question_defensively():
    # WorkflowState normally rejects blank questions at construction time;
    # bypass validation (model_construct) to reach the node's defensive check.
    state = WorkflowState.model_construct(question="   ")
    with pytest.raises(ValueError):
        analyze_node(state)


# ---------------------------------------------------------------------------
# 1. Graph compiles
# ---------------------------------------------------------------------------


def test_graph_compiles():
    graph = build_graph()
    app = compile_workflow()
    assert graph is not None
    assert app is not None
    # J3: the four branch nodes replaced the single J2 mock_agent node.
    nodes = {"analyze", "route", "legal_agent", "document_agent", "inheritance_calculator", "fallback", "validate"}
    assert nodes.issubset(set(graph.nodes.keys()))


# ---------------------------------------------------------------------------
# 2. French question traverses the graph
# ---------------------------------------------------------------------------


def test_french_question_traverses_graph():
    final = run_workflow(FRENCH_QUESTION)

    assert final.language == "fr"
    assert final.intent == IntentType.LEGAL_QUESTION.value
    assert final.selected_agent == SelectedAgent.LEGAL_AGENT.value
    # The mock answer is NOT exposed as final answer (no sources -> abstention)
    assert final.final_answer != MOCK_TEST_ANSWER_FR


# ---------------------------------------------------------------------------
# 3. Arabic question traverses the graph
# ---------------------------------------------------------------------------


def test_arabic_question_traverses_graph():
    final = run_workflow(ARABIC_QUESTION)

    assert final.language == "ar"
    assert final.intent == IntentType.LEGAL_QUESTION.value
    assert final.selected_agent == SelectedAgent.LEGAL_AGENT.value
    assert final.status == WorkflowStatus.COMPLETED.value


# ---------------------------------------------------------------------------
# 4. Final state is correctly populated
# ---------------------------------------------------------------------------


def test_final_state_is_fully_populated():
    final = run_workflow(FRENCH_QUESTION)

    assert final.question == FRENCH_QUESTION
    assert final.language is not None
    assert final.intent is not None
    assert final.selected_agent is not None
    assert final.agent_result is not None
    # J3: legal questions are handled by the simulated legal_agent node.
    assert final.agent_result["agent"] == "legal_agent"
    assert final.agent_result["status"] == "completed"
    # No fabricated sources
    assert final.sources == []
    assert final.status == WorkflowStatus.COMPLETED.value
    assert final.final_answer is not None
    assert final.errors == []
    assert final.iteration_count == 0


# ---------------------------------------------------------------------------
# 5. Empty question is rejected
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("bad_question", ["", "   "])
def test_empty_question_is_rejected(bad_question):
    app = compile_workflow()
    with pytest.raises(ValidationError):
        app.invoke({"question": bad_question})


def test_missing_question_is_rejected():
    app = compile_workflow()
    with pytest.raises(ValidationError):
        app.invoke({})


# ---------------------------------------------------------------------------
# 6. Mock error is controlled
# ---------------------------------------------------------------------------


def test_mock_error_is_controlled_without_crash():
    failing_question = f"{FRENCH_QUESTION} [simulate_agent_error]"
    final = run_workflow(failing_question)

    # No crash: the graph completed and mapped the failure to status failed
    assert final.status == WorkflowStatus.FAILED.value
    assert final.final_answer is None
    assert final.agent_result is not None
    assert final.agent_result["status"] == "failed"

    # Structured error recorded (F-10) — node updated in J3: the error is
    # raised inside the legal_agent branch (the old mock_agent node was split).
    assert len(final.errors) == 1
    error = final.errors[0]
    assert error.code == ERROR_CODE_AGENT_FAILED
    assert error.node == "legal_agent"


def test_validate_node_propagates_agent_failure():
    state = WorkflowState(question="test")
    state.agent_result = {"agent": "mock_agent", "status": "failed", "answer": None}
    updates = validate_node(state)
    assert updates["status"] == WorkflowStatus.FAILED.value
    assert updates["final_answer"] is None


# ---------------------------------------------------------------------------
# 7. Answer without sources never becomes verified legal information
# ---------------------------------------------------------------------------


def test_answer_without_sources_becomes_explicit_abstention():
    final = run_workflow(FRENCH_QUESTION)

    assert final.sources == []
    assert MOCK_TEST_ANSWER_FR not in (final.final_answer or "")
    assert final.final_answer == ABSTENTION_FR


def test_abstention_is_localized_in_arabic():
    final = run_workflow(ARABIC_QUESTION)
    assert final.final_answer == ABSTENTION_AR


def test_validate_node_with_sources_would_expose_answer():
    # Future behavior (J4+): when traceable sources exist, the answer is kept.
    state = WorkflowState(question=FRENCH_QUESTION, language="fr")
    state.sources = [
        {
            "document_id": "doc_test",
            "article_reference": "المادة 1",
            "content_excerpt": "excerpt for test",
        }
    ]
    state.agent_result = {
        "agent": "mock_agent",
        "status": "completed",
        "answer": "answer backed by sources",
    }
    updates = validate_node(state)
    assert updates["final_answer"] == "answer backed by sources"
    assert updates["status"] == WorkflowStatus.COMPLETED.value


# ---------------------------------------------------------------------------
# Pydantic <-> LangGraph interop guard
# ---------------------------------------------------------------------------


def test_run_workflow_returns_strict_pydantic_state():
    final = run_workflow(FRENCH_QUESTION)
    assert isinstance(final, WorkflowState)
    # Round-trip serialization must remain stable (contract with FastAPI)
    payload = final.model_dump_json()
    assert WorkflowState.model_validate_json(payload).question == FRENCH_QUESTION


# ===========================================================================
# J3 — Supervisor routing function (centralized, deterministic, testable)
# ===========================================================================


@pytest.mark.parametrize(
    ("intent", "expected_node"),
    [
        ("legal_question", "legal_agent"),
        ("document_analysis", "document_agent"),
        ("inheritance_calculation", "inheritance_calculator"),
        ("unknown", "fallback"),
        (None, "fallback"),
        ("", "fallback"),
        ("weather_forecast", "fallback"),
    ],
)
def test_select_node_for_intent_mapping(intent, expected_node):
    assert select_node_for_intent(intent) == expected_node


@pytest.mark.parametrize(
    "intent",
    ["legal_question", "document_analysis", "inheritance_calculation", "unknown"],
)
def test_route_node_records_selection_in_state(intent):
    state = WorkflowState(question="test question")
    state.intent = intent
    updates = route_node(state)
    assert updates["selected_agent"] == select_node_for_intent(intent)


def test_detect_intent_without_letters_is_unknown():
    # Pure digits/symbols cannot carry a legal intent -> fallback branch.
    assert detect_intent("12345 !!!") == "unknown"


# ===========================================================================
# J3 — Graph structure: every branch reaches validate
# ===========================================================================


def test_graph_structure_all_branches_reachable_and_converging():
    graph = build_graph().compile().get_graph()
    edges = {(e.source, e.target) for e in graph.edges}

    for branch in ("legal_agent", "document_agent", "inheritance_calculator", "fallback"):
        assert ("route", branch) in edges, f"route -> {branch} edge missing"
        assert (branch, "validate") in edges, f"{branch} -> validate edge missing"

    assert ("validate", "__end__") in edges
    assert ("__start__", "analyze") in edges
    assert ("analyze", "route") in edges


# ===========================================================================
# J3 — Branch integration tests (no network, no external API)
# ===========================================================================


def test_document_question_routes_to_document_agent():
    final = run_workflow("Analyse ce document PDF")

    assert final.intent == "document_analysis"
    assert final.selected_agent == "document_agent"
    assert final.agent_result["agent"] == "document_agent"
    # No OCR performed, no document content invented
    assert final.agent_result["extracted_text"] is None
    assert final.sources == []
    assert final.status == WorkflowStatus.COMPLETED.value
    assert final.final_answer == DOCUMENT_UNAVAILABLE_FR


def test_arabic_document_question_uses_arabic_abstention():
    final = run_workflow("حلل هذه الوثيقة")

    assert final.language == "ar"
    assert final.selected_agent == "document_agent"
    assert final.final_answer == DOCUMENT_UNAVAILABLE_AR


def test_inheritance_question_is_a_controlled_placeholder():
    final = run_workflow("Comment se fait le partage de l'héritage ?")

    assert final.intent == "inheritance_calculation"
    assert final.selected_agent == "inheritance_calculator"
    # Controlled refusal: no shares computed, no invented rules
    assert final.status == WorkflowStatus.FAILED.value
    assert final.final_answer is None
    assert final.agent_result["answer"] is None
    assert final.agent_result["error"] == ERROR_CODE_INHERITANCE_NOT_AVAILABLE
    assert any(
        error.code == ERROR_CODE_INHERITANCE_NOT_AVAILABLE for error in final.errors
    )


def test_arabic_inheritance_question_is_a_controlled_placeholder():
    final = run_workflow("كيف يتم تقاسم الميراث؟")

    assert final.language == "ar"
    assert final.selected_agent == "inheritance_calculator"
    assert final.status == WorkflowStatus.FAILED.value


def test_unknown_intent_routes_to_fallback():
    final = run_workflow("12345 !!!")

    assert final.intent == "unknown"
    assert final.selected_agent == "fallback"
    assert final.status == WorkflowStatus.COMPLETED.value
    assert final.final_answer == FALLBACK_REFORMULATE_FR
    # No legal content produced
    assert final.sources == []


def test_fallback_node_direct_call_and_validation():
    state = WorkflowState(question="blabla 42", language="fr", intent="unknown")
    updates = fallback_node(state)

    assert updates["agent_result"]["agent"] == "fallback"
    assert updates["agent_result"]["status"] == "completed"
    assert updates["agent_result"]["sources"] == []
    assert updates["agent_result"]["answer"] == FALLBACK_REFORMULATE_FR

    state.agent_result = updates["agent_result"]
    # In the real graph, route_node has already recorded the selection.
    state.selected_agent = "fallback"
    validated = validate_node(state)
    assert validated["final_answer"] == FALLBACK_REFORMULATE_FR
    assert validated["status"] == WorkflowStatus.COMPLETED.value


def test_fallback_arabic_message():
    state = WorkflowState(question="سؤال غامض", language="ar", intent="unknown")
    updates = fallback_node(state)
    assert updates["agent_result"]["answer"] == FALLBACK_REFORMULATE_AR


# ===========================================================================
# J3 — Controlled errors in each branch
# ===========================================================================


def test_document_branch_error_is_controlled():
    final = run_workflow(f"Analyse ce document PDF [simulate_agent_error]")

    assert final.status == WorkflowStatus.FAILED.value
    assert final.final_answer is None
    assert final.agent_result["status"] == "failed"
    assert len(final.errors) == 1
    assert final.errors[0].code == ERROR_CODE_AGENT_FAILED
    assert final.errors[0].node == "document_agent"


def test_inheritance_branch_error_is_controlled():
    final = run_workflow(f"Comment se fait le partage de l'héritage ? [simulate_agent_error]")

    assert final.status == WorkflowStatus.FAILED.value
    assert final.final_answer is None
    assert final.agent_result["status"] == "failed"
    assert len(final.errors) == 1
    assert final.errors[0].code == ERROR_CODE_AGENT_FAILED
    assert final.errors[0].node == "inheritance_calculator"


def test_legal_branch_error_is_controlled():
    # J2 test covers the legal branch via the marker; kept as explicit J3 check
    # on the renamed node.
    final = run_workflow(f"{FRENCH_QUESTION} [simulate_agent_error]")
    assert final.errors[0].node == "legal_agent"


def test_fallback_branch_never_raises_on_odd_input():
    # The fallback node is a pure deterministic function: it must not raise
    # for unusual characters (no external dependency, no error path needed).
    state = WorkflowState(question="§§§ 😱 « » 🎲 ??? ---")
    updates = fallback_node(state)
    assert updates["agent_result"]["status"] == "completed"


# ===========================================================================
# J3 — No branch fabricates sources; missing sources lead to abstention
# ===========================================================================


@pytest.mark.parametrize(
    "question",
    [
        FRENCH_QUESTION,                              # legal branch
        "Analyse ce document PDF",                    # document branch
        "Comment se fait le partage de l'héritage ?",  # inheritance branch
        "12345 !!!",                                  # fallback branch
    ],
)
def test_no_branch_fabricates_sources(question):
    final = run_workflow(question)
    assert final.sources == []
    assert final.agent_result["sources"] == []


def test_legal_answer_without_sources_still_abstains():
    # J2 behavior preserved: the simulated legal answer is discarded.
    final = run_workflow(FRENCH_QUESTION)
    assert final.final_answer == ABSTENTION_FR
    assert MOCK_TEST_ANSWER_FR not in (final.final_answer or "")
