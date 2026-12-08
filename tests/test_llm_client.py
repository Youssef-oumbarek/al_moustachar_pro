"""Mocked contract tests for Groq-first, Gemini-fallback generation."""

from unittest.mock import MagicMock, patch

import requests
import pytest

from backend.config import settings
from orchestration.adapters.llm_client import (
    GEMINI_API_BASE_URL,
    GROQ_CHAT_COMPLETIONS_URL,
    LLMAdapter,
    LLMProviderError,
)


def _response(status, payload):
    response = MagicMock()
    response.ok = 200 <= status < 300
    response.status_code = status
    response.json.return_value = payload
    return response


def test_groq_is_primary_and_uses_configured_model(monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "groq")
    monkeypatch.setattr(settings, "GROQ_API_KEY", "test-groq-key")
    monkeypatch.setattr(settings, "GROQ_MODEL", "groq-test-model")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "test-gemini-key")
    post = MagicMock(return_value=_response(200, {
        "choices": [{"message": {"content": "Réponse sourcée"}}]
    }))

    with patch("orchestration.adapters.llm_client.requests.post", post):
        answer = LLMAdapter().chat_completion([{"role": "user", "content": "Question"}])

    assert answer == "Réponse sourcée"
    assert post.call_count == 1
    args, kwargs = post.call_args
    assert args[0] == GROQ_CHAT_COMPLETIONS_URL
    assert kwargs["headers"]["Authorization"] == "Bearer test-groq-key"
    assert kwargs["json"]["model"] == "groq-test-model"


def test_gemini_fallback_on_groq_429(monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "groq")
    monkeypatch.setattr(settings, "GROQ_API_KEY", "test-groq-key")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "test-gemini-key")
    monkeypatch.setattr(settings, "GEMINI_MODEL", "gemini-test-model")
    post = MagicMock(side_effect=[
        _response(429, {"error": "do not log provider response body"}),
        _response(200, {"candidates": [{"content": {"parts": [{"text": "Réponse Gemini"}]}}]}),
    ])

    with patch("orchestration.adapters.llm_client.requests.post", post):
        answer = LLMAdapter().chat_completion([{"role": "user", "content": "Question"}])

    assert answer == "Réponse Gemini"
    assert post.call_count == 2
    _, gemini_kwargs = post.call_args
    assert post.call_args.args[0] == f"{GEMINI_API_BASE_URL}/gemini-test-model:generateContent"
    assert gemini_kwargs["headers"]["x-goog-api-key"] == "test-gemini-key"
    assert "test-gemini-key" not in post.call_args.args[0]


def test_provider_http_logs_include_status_and_reason_but_not_credentials(caplog, monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "groq")
    monkeypatch.setattr(settings, "GROQ_API_KEY", "test-groq-secret")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "test-gemini-secret")
    post = MagicMock(side_effect=[
        _response(404, {"error": "body that must not be logged"}),
        _response(429, {"error": "another body that must not be logged"}),
    ])
    with patch("orchestration.adapters.llm_client.requests.post", post):
        with pytest.raises(LLMProviderError):
            LLMAdapter().chat_completion([{"role": "user", "content": "Question"}])

    assert "HTTP 404" in caplog.text
    assert "model or endpoint not found" in caplog.text
    assert "HTTP 429" in caplog.text
    assert "rate limit or provider quota reached" in caplog.text
    assert "test-groq-secret" not in caplog.text
    assert "test-gemini-secret" not in caplog.text
    assert "body that must not be logged" not in caplog.text


def test_gemini_fallback_on_groq_timeout(monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "groq")
    monkeypatch.setattr(settings, "GROQ_API_KEY", "test-groq-key")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "test-gemini-key")
    post = MagicMock(side_effect=[
        requests.exceptions.Timeout(),
        _response(200, {"candidates": [{"content": {"parts": [{"text": "OK"}]}}]}),
    ])
    with patch("orchestration.adapters.llm_client.requests.post", post):
        assert LLMAdapter().chat_completion([{"role": "user", "content": "Question"}]) == "OK"
    assert post.call_count == 2


def test_no_configured_keys_fails_without_http_request(monkeypatch):
    monkeypatch.setattr(settings, "GROQ_API_KEY", "")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")
    with patch("orchestration.adapters.llm_client.requests.post") as post:
        with pytest.raises(LLMProviderError, match="not_configured"):
            LLMAdapter().chat_completion([{"role": "user", "content": "Question"}])
    post.assert_not_called()


def test_reflection_uses_configured_llm_and_parses_review_flag():
    from orchestration.nodes.reflection import reflection_node
    from orchestration.state import WorkflowState

    class StateWithContext(WorkflowState):
        context: dict = {}

    state = StateWithContext(
        question="Question juridique",
        context={
            "use_agentic_reflection": True,
            "candidate_answer": "Réponse candidate",
            "candidate_sources": ["Loi - article 1"],
            "candidate_confidence": 0.8,
        },
    )
    with patch.object(
        LLMAdapter,
        "chat_completion",
        return_value='{"requires_human_review": true, "reason": "Vérification requise."}',
    ) as generate:
        result = reflection_node(state)

    assert result["agentic_requires_human_review"] is True
    assert result["agentic_review"].startswith("{")
    assert generate.call_args.kwargs["max_tokens"] == 220


def test_reflection_provider_failure_escalates_to_human_review():
    from orchestration.nodes.reflection import reflection_node
    from orchestration.state import WorkflowState

    class StateWithContext(WorkflowState):
        context: dict = {}

    state = StateWithContext(
        question="Question juridique",
        confidence=0.9,
        context={
            "use_agentic_reflection": True,
            "candidate_answer": "Réponse",
            "candidate_sources": ["Moudawana - article 94"],
        },
    )
    with patch.object(LLMAdapter, "chat_completion", side_effect=LLMProviderError("providers unavailable")):
        result = reflection_node(state)
    assert result["agentic_requires_human_review"] is True
