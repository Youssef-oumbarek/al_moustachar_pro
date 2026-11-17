"""Tests for the shared workflow state schema (Task 0 — Phase J1).

Scope:
- valid state creation (minimal and full)
- safe defaults
- rejection of unsupported languages
- rejection of missing / blank required fields
- rejection of invalid statuses and iteration counters
- strict validation of sources and structured errors
- JSON round-trip preserving Arabic text (Unicode safety)
"""

import uuid

import pytest
from pydantic import ValidationError

from orchestration.state import (
    HARD_ITERATION_CAP,
    MAX_ITERATIONS,
    AgentStatus,
    ErrorEntry,
    HITLDecision,
    IntentType,
    LanguageCode,
    SelectedAgent,
    SourceReference,
    WorkflowState,
    WorkflowStatus,
)

ARABIC_QUESTION = "ما هي أحكام الحضانة في القانون المغربي؟"


# ---------------------------------------------------------------------------
# Valid creation and defaults
# ---------------------------------------------------------------------------


def test_minimal_valid_state_uses_safe_defaults():
    state = WorkflowState(question="Quels sont les droits du tuteur ?")

    assert state.question == "Quels sont les droits du tuteur ?"
    assert state.language is None
    assert state.intent is None
    assert state.selected_agent is None
    assert state.agent_result is None
    assert state.sources == []
    assert state.confidence is None
    assert state.requires_human_review is False
    assert state.final_answer is None
    assert state.errors == []
    assert state.iteration_count == 0
    assert state.status == WorkflowStatus.PROCESSING.value
    assert state.hitl_decision == HITLDecision.NOT_REQUIRED.value


def test_session_id_default_is_valid_uuid4():
    state = WorkflowState(question="test")
    parsed = uuid.UUID(state.session_id)
    assert parsed.version == 4


def test_full_valid_state_with_french_question():
    state = WorkflowState(
        question="Quels sont les droits du tuteur ?",
        language=LanguageCode.FRENCH,
        session_id="123e4567-e89b-42d3-a456-426614174000",
        intent=IntentType.LEGAL_QUESTION,
        selected_agent=SelectedAgent.LEGAL_AGENT,
        confidence=0.87,
        status=WorkflowStatus.COMPLETED,
    )

    # use_enum_values=True -> values are stored as plain strings
    assert state.language == "fr"
    assert state.intent == "legal_question"
    assert state.selected_agent == "legal_agent"
    assert state.status == "completed"
    assert state.confidence == 0.87


def test_full_valid_state_with_arabic_question():
    state = WorkflowState(question=ARABIC_QUESTION, language=LanguageCode.ARABIC)
    assert state.language == "ar"
    assert state.question == ARABIC_QUESTION


# ---------------------------------------------------------------------------
# Rejection: language
# ---------------------------------------------------------------------------


def test_unsupported_language_is_rejected():
    with pytest.raises(ValidationError) as exc_info:
        WorkflowState(question="Hello", language="en")
    assert "language" in str(exc_info.value)


def test_invalid_language_type_is_rejected():
    with pytest.raises(ValidationError):
        WorkflowState(question="Bonjour", language=123)


# ---------------------------------------------------------------------------
# Rejection: required fields
# ---------------------------------------------------------------------------


def test_missing_question_is_rejected():
    with pytest.raises(ValidationError) as exc_info:
        WorkflowState()
    assert "question" in str(exc_info.value)


def test_empty_question_is_rejected():
    with pytest.raises(ValidationError):
        WorkflowState(question="")


def test_whitespace_only_question_is_rejected():
    with pytest.raises(ValidationError) as exc_info:
        WorkflowState(question="   ")
    assert "blank" in str(exc_info.value)


def test_unknown_extra_fields_are_rejected():
    with pytest.raises(ValidationError):
        WorkflowState(question="test", unknown_field="nope")


# ---------------------------------------------------------------------------
# Rejection: statuses and counters
# ---------------------------------------------------------------------------


def test_invalid_workflow_status_is_rejected():
    with pytest.raises(ValidationError) as exc_info:
        WorkflowState(question="test", status="cancelled")
    assert "status" in str(exc_info.value)


def test_invalid_hitl_decision_is_rejected():
    with pytest.raises(ValidationError):
        WorkflowState(question="test", hitl_decision="maybe")


def test_invalid_intent_is_rejected():
    with pytest.raises(ValidationError):
        WorkflowState(question="test", intent="weather")


def test_negative_iteration_count_is_rejected():
    with pytest.raises(ValidationError):
        WorkflowState(question="test", iteration_count=-1)


def test_iteration_count_over_hard_cap_is_rejected():
    with pytest.raises(ValidationError):
        WorkflowState(question="test", iteration_count=HARD_ITERATION_CAP + 1)


def test_iteration_count_at_hard_cap_is_accepted():
    state = WorkflowState(question="test", iteration_count=HARD_ITERATION_CAP)
    assert state.iteration_count == HARD_ITERATION_CAP


def test_loop_invariant_max_iterations_within_hard_cap():
    # The bounded-loop design must always respect the schema-level safety cap.
    assert MAX_ITERATIONS <= HARD_ITERATION_CAP


# ---------------------------------------------------------------------------
# Confidence bounds
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("value", [-0.01, 1.01, 2.0])
def test_confidence_out_of_bounds_is_rejected(value):
    with pytest.raises(ValidationError):
        WorkflowState(question="test", confidence=value)


@pytest.mark.parametrize("value", [0.0, 0.5, 1.0])
def test_confidence_bounds_are_accepted(value):
    state = WorkflowState(question="test", confidence=value)
    assert state.confidence == value


# ---------------------------------------------------------------------------
# Sources (traceability F-03/F-04)
# ---------------------------------------------------------------------------


def test_valid_source_reference_with_arabic_article():
    source = SourceReference(
        document_id="code_famille_moudawana",
        document_title="Moudawana — Code de la famille",
        article_reference="المادة 5",
        content_excerpt="يجب أن يكون الوصي بالمسلم العادل...",
        language=LanguageCode.ARABIC,
    )
    assert source.article_reference == "المادة 5"


@pytest.mark.parametrize(
    "kwargs",
    [
        {"document_title": "x", "content_excerpt": "y"},  # missing document_id + article_reference
        {"document_id": "doc", "content_excerpt": "y"},  # missing article_reference
        {"document_id": "doc", "article_reference": "المادة 1"},  # missing content_excerpt
    ],
)
def test_source_reference_required_fields_are_enforced(kwargs):
    with pytest.raises(ValidationError):
        SourceReference(**kwargs)


def test_state_rejects_source_missing_required_fields():
    with pytest.raises(ValidationError):
        WorkflowState(
            question="test",
            sources=[{"document_title": "only a title"}],
        )


# ---------------------------------------------------------------------------
# Structured errors
# ---------------------------------------------------------------------------


def test_error_entry_defaults_to_utc_timestamp():
    entry = ErrorEntry(code="AGENT_TIMEOUT", message="Legal Agent timed out", node="legal_agent_node")
    assert entry.timestamp.tzinfo is not None


def test_error_entry_requires_code_and_message():
    with pytest.raises(ValidationError):
        ErrorEntry(code="ONLY_CODE")


# ---------------------------------------------------------------------------
# Serialization / Unicode safety
# ---------------------------------------------------------------------------


def test_json_roundtrip_preserves_arabic_text():
    state = WorkflowState(
        question=ARABIC_QUESTION,
        language=LanguageCode.ARABIC,
        sources=[
            {
                "document_id": "code_famille_moudawana",
                "article_reference": "المادة 12",
                "content_excerpt": "الحضانة حفظ التربوة والتأديب ورعاية المحضون.",
            }
        ],
    )

    payload = state.model_dump_json()
    assert ARABIC_QUESTION in payload
    assert "المادة 12" in payload

    restored = WorkflowState.model_validate_json(payload)
    assert restored.question == ARABIC_QUESTION
    assert restored.sources[0].article_reference == "المادة 12"


def test_agent_status_nomenclature_matches_provisional_contracts():
    # Documents (and freezes) the provisional agent-level nomenclature from
    # the individual briefs of Amal (queued/processing/completed/needs_review/failed)
    # plus a TIMEOUT state needed by the orchestration error handling.
    assert set(AgentStatus) == {
        AgentStatus.QUEUED,
        AgentStatus.PROCESSING,
        AgentStatus.COMPLETED,
        AgentStatus.NEEDS_REVIEW,
        AgentStatus.FAILED,
        AgentStatus.TIMEOUT,
    }
    # WorkflowState itself never stores an AgentStatus: agent results stay
    # opaque (agent_result) until the per-agent contracts are frozen.
    assert "agent_result" in WorkflowState.model_fields
    assert WorkflowState.model_fields["agent_result"].annotation is not AgentStatus


def test_workflow_status_nomenclature_matches_ui_contract():
    # Global statuses shared with the frontend (Samia).
    assert set(WorkflowStatus) == {
        WorkflowStatus.PROCESSING,
        WorkflowStatus.COMPLETED,
        WorkflowStatus.NEEDS_REVIEW,
        WorkflowStatus.REJECTED,
        WorkflowStatus.FAILED,
    }
