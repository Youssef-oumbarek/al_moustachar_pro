"""Unit tests for Astra DB and Langflow client adapters."""

import pytest
from unittest.mock import MagicMock, patch
from orchestration.adapters.astra_client import (
    AstraDBAdapter,
    AstraVectorizeError,
    COLL_LEGAL_ARTICLES,
    COLL_FAQ_ENTRIES,
)
from backend.config import settings
from orchestration.adapters.langflow_client import LangflowClient, LangflowClientError
from orchestration.adapters.openrouter_client import OpenRouterAdapter, OpenRouterAPIError


def test_astra_adapter_missing_credentials_raises():
    with patch.dict("os.environ", {}, clear=True):
        with pytest.raises(ValueError, match="Astra DB credentials missing"):
            AstraDBAdapter(api_endpoint=None, application_token=None)


def test_astra_adapter_instantiates_with_params():
    adapter = AstraDBAdapter(
        api_endpoint="https://mock-endpoint.astra.datastax.com",
        application_token="AstraCS:mock:token",
        keyspace="test_keyspace",
    )
    assert adapter.keyspace == "test_keyspace"
    assert adapter.api_endpoint == "https://mock-endpoint.astra.datastax.com"


def test_langflow_client_missing_url_defaults(monkeypatch):
    monkeypatch.delenv("LANGFLOW_SERVER_URL", raising=False)
    client = LangflowClient(server_url=None)
    assert client.server_url == "http://localhost:7860"


def test_langflow_client_custom_env_url(monkeypatch):
    monkeypatch.setenv("LANGFLOW_SERVER_URL", "https://stg-agentic.abafusion.ai")
    client = LangflowClient()
    assert client.server_url == "https://stg-agentic.abafusion.ai"
    assert "x-api-key" in client._get_headers()


def test_langflow_client_extract_result_handles_empty():
    client = LangflowClient()
    res = client._extract_result({})
    assert res["text"] == ""
    assert res["raw"] == {}


def test_langflow_client_extract_result_parses_outputs():
    client = LangflowClient()
    mock_payload = {
        "session_id": "session-123",
        "outputs": [
            {
                "outputs": [
                    {
                        "results": {
                            "message": {
                                "text": "Bonjour, ceci est une réponse juridique."
                            }
                        }
                    }
                ]
            }
        ],
    }
    res = client._extract_result(mock_payload)
    assert res["text"] == "Bonjour, ceci est une réponse juridique."
    assert res["session_id"] == "session-123"


@patch("orchestration.adapters.openrouter_client.requests.post")
def test_openrouter_embedding_uses_canonical_embedding_slug(mock_post):
    response = MagicMock()
    response.ok = True
    response.json.return_value = {"data": [{"embedding": [0.1] * 1536}]}
    mock_post.return_value = response

    adapter = OpenRouterAdapter(api_key="mock-key")
    adapter.generate_embedding("Question juridique", model="text-embedding-3-large")

    assert mock_post.call_args.kwargs["json"]["model"] == "openai/text-embedding-3-large"


@patch("orchestration.adapters.openrouter_client.requests.post")
def test_openrouter_embedding_402_explains_billing_configuration(mock_post):
    response = MagicMock()
    response.ok = False
    response.status_code = 402
    mock_post.return_value = response

    adapter = OpenRouterAdapter(api_key="mock-key")
    with pytest.raises(OpenRouterAPIError, match="HTTP 402.*credits or enable billing"):
        adapter.generate_embedding("Question juridique")


# ---------------------------------------------------------------------------
# Astra Vectorize
# ---------------------------------------------------------------------------


def _mock_adapter():
    return AstraDBAdapter(
        api_endpoint="https://mock-endpoint.astra.datastax.com",
        application_token="AstraCS:mock:token",
        keyspace="test_keyspace",
    )


def test_init_collections_creates_vectorize_service_collections():
    adapter = _mock_adapter()
    adapter.db = MagicMock()
    adapter.db.list_collection_names.return_value = []

    results = adapter.init_collections()

    assert results[COLL_LEGAL_ARTICLES] == "created (vectorize)"
    assert results[COLL_FAQ_ENTRIES] == "created (vectorize)"

    created = {
        call.args[0]: call.kwargs["definition"]
        for call in adapter.db.create_collection.call_args_list
        if "definition" in call.kwargs
    }
    for coll_name in (COLL_LEGAL_ARTICLES, COLL_FAQ_ENTRIES):
        vector = created[coll_name].vector
        assert vector.dimension is None, "Vectorize collections must not pin a dimension"
        assert vector.service.provider == settings.ASTRA_VECTORIZE_PROVIDER
        assert vector.service.model_name == settings.ASTRA_VECTORIZE_MODEL


def test_vectorize_search_articles_sorts_by_dollar_vectorize():
    adapter = _mock_adapter()
    fake_coll = MagicMock()
    fake_coll.find.return_value = [{"_id": "a1", "$similarity": 0.91}]

    with patch.object(adapter, "get_collection", return_value=fake_coll):
        results = adapter.vectorize_search_articles("ما هي المتعة؟", limit=3)

    kwargs = fake_coll.find.call_args.kwargs
    assert kwargs["sort"] == {"$vectorize": "ما هي المتعة؟"}
    assert kwargs["include_similarity"] is True
    assert kwargs["limit"] == 3
    assert results[0]["$similarity"] == 0.91


def test_vectorize_search_rejects_blank_query():
    adapter = _mock_adapter()
    with pytest.raises(ValueError, match="non-empty query text"):
        adapter.vectorize_search_articles("   ")


def test_vectorize_search_wraps_provider_errors():
    adapter = _mock_adapter()
    fake_coll = MagicMock()

    class FakeAstraHttpError(RuntimeError):
        status_code = 401

        def __str__(self):
            return "sensitive provider response body"

    fake_coll.find.side_effect = FakeAstraHttpError()

    with patch.object(adapter, "get_collection", return_value=fake_coll):
        with pytest.raises(AstraVectorizeError, match="HTTP 401.*authentication rejected") as error:
            adapter.vectorize_search_articles("question")
    assert COLL_LEGAL_ARTICLES in str(error.value)
    assert "sensitive provider response body" not in str(error.value)


def test_rag_agent_uses_vectorize_and_real_similarity(monkeypatch):
    from orchestration.nodes.legal import execute_rag_legal_agent
    from orchestration.state import WorkflowState

    matches = [
        {
            "law_name": "مدونة الأسرة",
            "article_number": "84",
            "source_contenu": "نص المادة الرابعة والثمانين",
            "$similarity": 0.8,
        },
        {
            "law_name": "مدونة الأسرة",
            "article_number": "85",
            "source_contenu": "نص المادة الخامسة والثمانين",
            "$similarity": 0.6,
        },
    ]
    fake_astra = MagicMock()
    fake_astra.search_legal_articles.return_value = matches
    fake_llm = MagicMock()
    fake_llm.chat_completion.return_value = "Réponse sourcée"

    monkeypatch.setattr(
        "orchestration.adapters.astra_client.AstraDBAdapter", lambda: fake_astra
    )
    monkeypatch.setattr(
        "orchestration.adapters.llm_client.LLMAdapter",
        lambda: fake_llm,
    )

    result = execute_rag_legal_agent(
        WorkflowState(question="ما هي المتعة؟", language="ar")
    )

    fake_astra.search_legal_articles.assert_called_once()
    assert result["confidence"] == pytest.approx(0.7)
    assert result["answer"] == "Réponse sourcée"
    # The grounding prompt must carry the real article body from source_contenu.
    prompt = fake_llm.chat_completion.call_args.kwargs["messages"][0]["content"]
    assert "نص المادة الرابعة والثمانين" in prompt


def test_ingestion_uses_dollar_vectorize_without_openrouter(monkeypatch):
    import importlib.util

    from pathlib import Path

    script_path = Path(__file__).resolve().parents[1] / "scripts" / "ingest_corpus.py"
    spec = importlib.util.spec_from_file_location("ingest_corpus_under_test", script_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    fake_adapter = MagicMock()
    fake_articles = MagicMock()
    fake_faq = MagicMock()
    fake_adapter.ensure_vectorize_collection.return_value = True
    fake_adapter.get_collection.side_effect = (
        lambda name: fake_articles if "articles" in name else fake_faq
    )
    fake_adapter.find = MagicMock()
    monkeypatch.setattr(module, "AstraDBAdapter", lambda: fake_adapter)

    pipeline = module.IngestionPipeline()
    # Existing IDs lookup returns nothing so both records are inserted.
    monkeypatch.setattr(module.IngestionPipeline, "get_existing_ids", lambda self, name: set())

    pipeline.ingest_records(
        [
            {
                "_id": "art_1",
                "law_name": "مدونة الأسرة",
                "reference_original": "المادة 84",
                "source_contenu": "نص المادة",
            }
        ],
        [],
    )

    inserted = fake_articles.insert_many.call_args.args[0]
    assert inserted[0]["$vectorize"].startswith("مدونة الأسرة - المادة 84")
    assert "$vector" not in inserted[0]
    assert module.IngestionPipeline.build_vectorize_text("   ") == "[Texte vide]"


def test_ingestion_truncates_oversized_indexed_fields_and_vectorize_input():
    import importlib.util
    from pathlib import Path

    script_path = Path(__file__).resolve().parents[1] / "scripts" / "ingest_corpus.py"
    spec = importlib.util.spec_from_file_location("ingest_corpus_truncation", script_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    pipeline = module.IngestionPipeline.__new__(module.IngestionPipeline)
    long_arabic = "هذا نص قانوني طويل جدا " * 1200

    prepared = pipeline.prepare_document(
        {"_id": "art_long", "source_contenu": long_arabic}
    )
    assert prepared["content_truncated"] is True
    assert len(prepared["source_contenu"].encode("utf-8")) <= 7900
    assert prepared["source_contenu"]  # UTF-8 safe truncation, not empty

    vectorize_text = pipeline.build_vectorize_text(long_arabic)
    assert len(vectorize_text) == 480
