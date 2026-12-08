"""Tests for Reflection node, Human Review (HITL) node, and OpenRouter Adapter."""

import pytest
from unittest.mock import MagicMock, patch

from orchestration.state import (
    WorkflowState,
    WorkflowStatus,
    SelectedAgent,
    AgentStatus,
    SourceReference,
)
from orchestration.nodes.reflection import reflection_node
from orchestration.nodes.human_review import human_review_node
from orchestration.nodes.inheritance import inheritance_node
from orchestration.adapters.openrouter_client import OpenRouterAdapter


def test_reflection_node_validates_sources():
    state = WorkflowState(
        question="ما هي شروط الحضانة؟",
        confidence=0.85,
        sources=[
            SourceReference(
                document_id="moudawana",
                article_reference="المادة 171",
                content_excerpt="شروط الحضانة...",
            )
        ],
    )
    result = reflection_node(state)
    assert result["status"] == WorkflowStatus.COMPLETED.value
    assert result["iteration_count"] == 1


def test_reflection_node_increments_and_abstained_on_max_iterations():
    state = WorkflowState(
        question="Question ambiguë",
        iteration_count=2,  # next iteration = 3 == MAX_ITERATIONS
        confidence=0.3,
        sources=[],
    )
    result = reflection_node(state)
    assert result["iteration_count"] == 3
    assert result["status"] == WorkflowStatus.NEEDS_REVIEW.value
    assert result["sources"] == []
    assert result["confidence"] <= 0.35
    assert result["requires_human_review"] is True


def test_human_review_node_flags_state():
    state = WorkflowState(question="Question complexe nécessitant validation juriste")
    result = human_review_node(state)
    assert result["status"] == WorkflowStatus.NEEDS_REVIEW.value
    assert result["requires_human_review"] is True


def test_inheritance_node_with_structured_input():
    class StateWithContext(WorkflowState):
        context: dict = {}

    state = StateWithContext(
        question="حساب الإرث لزوجة وابنين وبنت",
        context={
            "inheritance_input": {
                "deceased_gender": "M",
                "total_assets": 240000.0,
                "debts": 0.0,
                "num_wives_married": 1,
                "num_sons": 2,
                "num_daughters": 1,
            }
        },
    )

    result = inheritance_node(state)
    assert result["status"] == WorkflowStatus.PROCESSING.value
    assert result["agent_result"]["status"] == AgentStatus.COMPLETED.value
    assert "حساب التركة الشرعي" in result["agent_result"]["answer"]
    assert len(result["sources"]) > 0


@patch("requests.post")
def test_openrouter_adapter_mocked_calls(mock_post):
    # Mock embedding
    mock_post.return_value.status_code = 200
    mock_post.return_value.json.return_value = {
        "data": [{"embedding": [0.1] * 1536}]
    }

    adapter = OpenRouterAdapter(api_key="mock-key")
    vec = adapter.generate_embedding("Test question")
    assert len(vec) == 1536
    assert vec[0] == 0.1

    # Mock chat completion
    mock_post.return_value.json.return_value = {
        "choices": [{"message": {"content": "Réponse juridique officielle."}}]
    }
    answer = adapter.chat_completion(messages=[{"role": "user", "content": "Question"}])
    assert answer == "Réponse juridique officielle."


@patch("orchestration.adapters.openrouter_client.requests.post")
def test_openrouter_empty_primary_completion_tries_fast_model(mock_post):
    empty = MagicMock(status_code=200)
    empty.json.return_value = {"choices": [{"message": {"content": None}}]}
    fallback = MagicMock(status_code=200)
    fallback.json.return_value = {
        "choices": [{"message": {"content": "Réponse de secours."}}]
    }
    mock_post.side_effect = [empty, fallback]

    adapter = OpenRouterAdapter(api_key="mock-key")
    adapter.fast_model = "fallback-test-model"
    result = adapter.chat_completion(messages=[{"role": "user", "content": "Question"}])

    assert result == "Réponse de secours."
    assert mock_post.call_count == 2


@patch("orchestration.adapters.openrouter_client.requests.post")
def test_openrouter_empty_completions_fail_without_returning_none(mock_post):
    empty = MagicMock(status_code=200)
    empty.json.return_value = {"choices": [{"message": {"content": None}}]}
    mock_post.side_effect = [empty, empty]

    adapter = OpenRouterAdapter(api_key="mock-key")
    adapter.fast_model = "fallback-test-model"
    with pytest.raises(RuntimeError, match="empty or malformed completion"):
        adapter.chat_completion(messages=[{"role": "user", "content": "Question"}])
