"""Mocked HTTP contract tests for the Agentic AI workflow adapter."""

import httpx
import pytest
from unittest.mock import MagicMock, patch

from orchestration.adapters.langflow_client import LangflowClient, LangflowClientError


def _mock_http_response(payload, status_code=200):
    response = MagicMock()
    response.status_code = status_code
    response.json.return_value = payload
    response.text = "provider error body must not be echoed"
    session = MagicMock()
    session.post.return_value = response
    client_context = MagicMock()
    client_context.__enter__.return_value = session
    return client_context, session


def test_legal_workflow_posts_to_configured_url_with_bearer_auth(monkeypatch):
    endpoint = "https://stg-agentic.abafusion.ai/api/v1/run/almoustachar_legal_agent-1"
    monkeypatch.setenv("AGENTIC_LEGAL_AGENT_URL", endpoint)
    context, session = _mock_http_response({"text": "Réponse en français"})

    with patch("orchestration.adapters.langflow_client.httpx.Client", return_value=context) as client_factory:
        result = LangflowClient(api_token="test-only-token", timeout=4).run_legal_agent(
            "Question juridique", session_id="session-test"
        )

    client_factory.assert_called_once_with(timeout=4)
    call = session.post.call_args
    assert call.args[0] == endpoint
    assert call.kwargs["headers"]["Authorization"] == "Bearer test-only-token"
    assert call.kwargs["headers"]["x-api-key"] == "test-only-token"
    assert call.kwargs["json"]["input_value"] == "Question juridique"
    assert call.kwargs["json"]["session_id"] == "session-test"
    assert result["text"] == "Réponse en français"


@pytest.mark.parametrize(
    "env_key, method_name, endpoint",
    [
        ("AGENTIC_LEGAL_AGENT_URL", "run_legal_agent", "almoustachar_legal_agent-1"),
        ("AGENTIC_REFLECTION_AGENT_URL", "run_reflection_agent", "almoustachar_reflection_agent-1"),
        ("AGENTIC_INHERITANCE_AGENT_URL", "run_inheritance_agent", "almoustachar_inheritance_agent"),
        ("AGENTIC_FALLBACK_AGENT_URL", "run_fallback_agent", "almoustachar_fallback_agent-1"),
        ("AGENTIC_DOCUMENT_AGENT_URL", "run_document_agent", "almoustachar_document_agent-1"),
    ],
)
def test_each_agent_method_uses_its_configured_endpoint(monkeypatch, env_key, method_name, endpoint):
    configured_url = f"https://stg-agentic.abafusion.ai/api/v1/run/{endpoint}"
    monkeypatch.setenv(env_key, configured_url)
    context, session = _mock_http_response({"message": "ok"})

    with patch("orchestration.adapters.langflow_client.httpx.Client", return_value=context):
        method = getattr(LangflowClient(api_token="test-only-token"), method_name)
        method("workflow input")

    assert session.post.call_args.args[0] == configured_url


@pytest.mark.parametrize(
    "payload, expected",
    [
        ({"result": "Réponse simple"}, "Réponse simple"),
        ({"message": {"text": "مرحباً"}}, "مرحباً"),
        ({"outputs": [{"outputs": [{"results": {"message": {"text": "nested"}}}]}]}, "nested"),
        ({"text": "Réponse directe"}, "Réponse directe"),
        ({"result": {"answer": "Réponse answer"}}, "Réponse answer"),
    ],
)
def test_extract_result_supports_common_agentic_response_envelopes(payload, expected):
    result = LangflowClient()._extract_result(payload)
    assert result["text"] == expected
    assert result["raw"] == payload


def test_non_success_http_response_is_a_safe_workflow_error(monkeypatch):
    monkeypatch.setenv(
        "AGENTIC_FALLBACK_AGENT_URL",
        "https://stg-agentic.abafusion.ai/api/v1/run/almoustachar_fallback_agent-1",
    )
    context, _ = _mock_http_response({"message": "unauthorized"}, status_code=401)
    with patch("orchestration.adapters.langflow_client.httpx.Client", return_value=context):
        with pytest.raises(LangflowClientError, match="HTTP 401") as error:
            LangflowClient(api_token="test-only-token").run_fallback_agent("question")
    assert "provider error body" not in str(error.value)
    assert "test-only-token" not in str(error.value)


def test_timeout_is_translated_to_actionable_error(monkeypatch):
    monkeypatch.setenv(
        "AGENTIC_DOCUMENT_AGENT_URL",
        "https://stg-agentic.abafusion.ai/api/v1/run/almoustachar_document_agent-1",
    )
    session = MagicMock()
    session.post.side_effect = httpx.ReadTimeout("request timed out")
    context = MagicMock()
    context.__enter__.return_value = session
    with patch("orchestration.adapters.langflow_client.httpx.Client", return_value=context):
        with pytest.raises(LangflowClientError, match="timed out after 3.0s"):
            LangflowClient(api_token="test-only-token", timeout=3).run_document_agent("document")


def test_fallback_node_uses_local_copy_when_workflow_is_unavailable(monkeypatch):
    from orchestration.nodes.fallback import fallback_node
    from orchestration.state import WorkflowState

    def unavailable(*args, **kwargs):
        raise LangflowClientError("Agentic AI request timed out")

    monkeypatch.setattr(LangflowClient, "run_fallback_agent", unavailable)

    class StateWithContext(WorkflowState):
        context: dict = {}

    result = fallback_node(
        StateWithContext(question="Question hors périmètre", language="fr", context={"use_agentic": True})
    )
    assert "Je n'ai pas reconnu votre demande" in result["agent_result"]["answer"]


def test_document_analysis_reports_unavailable_when_both_providers_fail(monkeypatch):
    from orchestration.nodes.document import execute_live_document_analysis

    def unavailable(*args, **kwargs):
        raise LangflowClientError("Agentic AI request timed out")

    monkeypatch.setattr(LangflowClient, "run_document_agent", unavailable)
    llm = MagicMock()
    llm.chat_completion.side_effect = RuntimeError("provider unavailable")
    fake_astra = MagicMock()
    fake_astra.vectorize_search_articles.return_value = [{
        "law_name": "DOC", "article_number": "230",
        "source_contenu": "Les conventions l?galement form?es tiennent lieu de loi.",
        "$similarity": 0.8,
    }]
    with patch("orchestration.adapters.astra_client.AstraDBAdapter", return_value=fake_astra), patch(
        "orchestration.adapters.llm_client.LLMAdapter", return_value=llm
    ):
        result = execute_live_document_analysis("Texte juridique ? analyser", "fr")

    assert result["confidence"] == 0.0
    assert result["sources"] == ["DOC - article 230"]
    assert result["requires_human_review"] is True
    assert result["error"] == "ANALYSIS_UNAVAILABLE"
    assert "Des sources juridiques ont ete trouvees" in result["answer"]


def test_document_analysis_handles_empty_llm_completion(monkeypatch):
    from orchestration.nodes.document import execute_live_document_analysis

    monkeypatch.setattr(
        LangflowClient,
        "run_document_agent",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            LangflowClientError("Agentic AI request timed out")
        ),
    )
    fake_astra = MagicMock()
    fake_astra.vectorize_search_articles.return_value = [{
        "law_name": "DOC", "article_number": "230",
        "source_contenu": "Official source excerpt.", "$similarity": 0.8,
    }]
    llm = MagicMock()
    llm.chat_completion.return_value = None
    with patch("orchestration.adapters.astra_client.AstraDBAdapter", return_value=fake_astra), patch(
        "orchestration.adapters.llm_client.LLMAdapter", return_value=llm
    ):
        result = execute_live_document_analysis("Legal text to analyze", "en")

    assert result["status"] == "degraded"
    assert result["error"] == "ANALYSIS_UNAVAILABLE"
    assert result["confidence"] == 0.0
    assert result["sources"] == ["DOC - article 230"]
    assert result["requires_human_review"] is True
