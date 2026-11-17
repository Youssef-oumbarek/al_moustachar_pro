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
    ERROR_CODE_AGENT_FAILED,
    MOCK_TEST_ANSWER_FR,
    analyze_node,
    build_graph,
    compile_workflow,
    detect_intent,
    detect_language,
    run_workflow,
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
    nodes = {"analyze", "route", "mock_agent", "validate"}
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
    assert final.agent_result["agent"] == "mock_agent"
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

    # Structured error recorded (F-10)
    assert len(final.errors) == 1
    error = final.errors[0]
    assert error.code == ERROR_CODE_AGENT_FAILED
    assert error.node == "mock_agent_node"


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
