"""Tests for AL-MOUSTACHAR Model Context Protocol (MCP) Server and Client."""

import pytest
import json
from pathlib import Path
from unittest.mock import MagicMock, patch
from mcp_server.server import (
    mcp_server,
    moroccan_legal_search,
    calculate_moudawana_inheritance,
    audit_legal_document,
    verify_legal_citations,
)
from orchestration.adapters.mcp_client import ALMoustacharMCPClient


def _fake_astra(matches=None, error=None):
    """Build an AstraDBAdapter replacement for hermetic MCP tests."""
    fake = MagicMock()
    if error is not None:
        fake.vectorize_search_articles.side_effect = error
    else:
        fake.vectorize_search_articles.return_value = matches or []
    return fake


def test_mcp_server_registers_all_four_tools():
    """Verify that all 4 Moroccan LegalTech tools are registered."""
    tools = mcp_server._tool_manager.list_tools()
    tool_names = [t.name for t in tools]
    assert len(tools) == 4
    assert "moroccan_legal_search" in tool_names
    assert "calculate_moudawana_inheritance" in tool_names
    assert "audit_legal_document" in tool_names
    assert "verify_legal_citations" in tool_names


def test_commercial_lease_corpus_contains_official_article_33():
    """The resolutory-clause rule must exist in the local source corpus."""
    files = list(Path("data/corpus/data loi maroc").rglob("*49.16*.json"))
    assert len(files) == 1
    records = json.loads(files[0].read_text(encoding="utf-8"))
    article = next(
        (item for item in records if item.get("reference") == "\u0627\u0644\u0645\u0627\u062f\u0629 33"),
        None,
    )
    assert article is not None
    assert "\u062b\u0644\u0627\u062b\u0629 \u0623\u0634\u0647\u0631" in article["contenu"]
    assert "15 \u064a\u0648\u0645\u0627" in article["contenu"]


def test_mcp_moroccan_legal_search_uses_dollar_vectorize():
    """Search delegates embedding to Astra Vectorize and maps stored fields."""
    match = {
        "law_name": "مدونة الأسرة",
        "article_number": "84",
        "domain_name_ar": "المادة الأسرية",
        "source_contenu": "تشمل مستحقات الزوجة المتعة.",
        "$similarity": 0.88,
    }
    fake = _fake_astra(matches=[match])

    with patch("orchestration.adapters.astra_client.AstraDBAdapter", return_value=fake):
        res = moroccan_legal_search(
            query="ما هي المتعة وفق القانون المغربي؟", domain="famille"
        )

    assert res["status"] == "success"
    assert res["results_count"] == 1
    assert res["articles"][0]["content"].startswith("تشمل مستحقات")
    assert res["articles"][0]["domain"] == "المادة الأسرية"

    call = fake.vectorize_search_articles.call_args.kwargs
    assert call["query_text"] == "ما هي المتعة وفق القانون المغربي؟"
    assert call["filter_dict"] == {"domain_name_ar": "المادة الأسرية"}


def test_mcp_moudawana_alias_fetches_article_114_without_vector_search():
    fake = _fake_astra(matches=[])
    fake.find_articles_by_metadata.return_value = [{
        "law_name": "مدونة الأسرة",
        "article_number": "114",
        "domain_name_ar": "المادة الأسرية",
        "source_contenu": "Texte de test.",
    }]
    with patch("orchestration.adapters.astra_client.AstraDBAdapter", return_value=fake):
        result = moroccan_legal_search("إجراءات الطلاق بالتراضي مدونة الأسرة", domain="Moudawana")

    fake.find_articles_by_metadata.assert_called_once_with(
        {"law_name": "مدونة الأسرة", "article_number": {"$in": ["114"]}}, limit=5
    )
    fake.vectorize_search_articles.assert_not_called()
    assert result["status"] == "success"
    assert result["articles"][0]["article_number"] == "114"


def test_mcp_moroccan_legal_search_failure_never_fabricates_results():
    """Search failures must be visible and must never return a fabricated article."""
    fake = _fake_astra(error=RuntimeError("Astra unavailable"))
    with patch("orchestration.adapters.astra_client.AstraDBAdapter", return_value=fake):
        res = moroccan_legal_search(query="Question juridique", domain="commercial")
    assert res["status"] == "degraded"
    assert res["results_count"] == 0
    assert res["articles"] == []
    assert res["error"] == "LEGAL_SEARCH_UNAVAILABLE"


def test_mcp_calculate_moudawana_inheritance():
    """Verify deterministic estate calculation through MCP tool."""
    res = calculate_moudawana_inheritance(
        deceased_gender="male",
        total_assets=240000.0,
        debts=0.0,
        num_wives_married=1,
        num_sons=2,
        num_daughters=1,
    )
    assert res["is_valid"] is True
    assert res["net_estate"] == 240000.0
    assert len(res["heir_shares"]) >= 1
    assert any("341" in ref or "322" in ref for ref in res["legal_references"])


def test_mcp_audit_legal_document():
    """Audit obtains the specific Article 33 by metadata, not semantic rank alone."""
    sample_doc = (
        "CONTRAT DE BAIL COMMERCIAL. Bailleur: Soci\u00e9t\u00e9 X. Preneur: Soci\u00e9t\u00e9 Y. "
        "Loyer: 10000 MAD. R\u00e9siliation sans mise en demeure sous 24 heures."
    )
    fake = _fake_astra(matches=[{
        "law_name": "Loi 49-16", "article_number": "25",
        "source_contenu": "Cession du bail.", "$similarity": 0.8,
    }])
    fake.find_articles_by_metadata.return_value = [{
        "_id": "law-49-16-33", "law_name": "Loi 49-16", "article_number": "33",
        "source_contenu": "Mise en demeure et condition r\u00e9solutoire.", "$similarity": 0.91,
    }]
    with (
        patch("orchestration.adapters.astra_client.AstraDBAdapter", return_value=fake),
        patch("orchestration.adapters.llm_client.LLMAdapter.chat_completion", return_value=None),
        patch(
            "orchestration.adapters.langflow_client.LangflowClient.run_document_agent",
            return_value={"text": "Analyse structur\u00e9e du bail commercial et des clauses \u00e0 v\u00e9rifier."},
        ) as agent,
    ):
        res = audit_legal_document(document_text=sample_doc, language="fr")
    assert res["status"] == "completed"
    assert "Loi 49-16 - article 33" in res["sources"]
    assert "SOURCES JURIDIQUES DU CORPUS" in agent.call_args.kwargs["document_text"]
    assert fake.vectorize_search_articles.call_args.kwargs["filter_dict"] == {
        "domain_name_ar": "\u0627\u0644\u0645\u0627\u062f\u0629 \u0627\u0644\u062a\u062c\u0627\u0631\u064a\u0629"
    }
    assert fake.find_articles_by_metadata.call_args.args[0] == {
        "article_number": "33",
        "domain_name_ar": "\u0627\u0644\u0645\u0627\u062f\u0629 \u0627\u0644\u062a\u062c\u0627\u0631\u064a\u0629",
    }
    assert len(res["analysis_report"]) > 20
    assert res["confidence"] >= 0.7


def test_mcp_document_audit_abstains_when_no_legal_sources():
    fake = _fake_astra(matches=[])
    fake.find_articles_by_metadata.return_value = []
    with patch("orchestration.adapters.astra_client.AstraDBAdapter", return_value=fake), patch(
        "orchestration.adapters.langflow_client.LangflowClient.run_document_agent"
    ) as agent, patch("orchestration.adapters.openrouter_client.OpenRouterAdapter") as openrouter:
        result = audit_legal_document(
            document_text="Contrat de bail commercial et clause r\u00e9solutoire.", language="fr"
        )
    assert result["status"] == "degraded"
    assert result["analysis_report"].startswith("Aucun texte juridique pertinent")
    assert result["sources"] == []
    assert result["confidence"] == 0.0
    assert result["error"] == "NO_RELEVANT_LEGAL_SOURCE"
    assert agent.called is False
    assert openrouter.called is False


def test_mcp_document_audit_ignores_irrelevant_articles_for_lease_termination():
    fake = _fake_astra(matches=[{
        "law_name": "\u0627\u0644\u0642\u0627\u0646\u0648\u0646 \u0631\u0642\u0645 49.16 \u0627\u0644\u0645\u062a\u0639\u0644\u0642 \u0628\u0643\u0631\u0627\u0621 \u0627\u0644\u0645\u062d\u0644\u0627\u062a \u0627\u0644\u062a\u062c\u0627\u0631\u064a\u0629",
        "article_number": "25",
        "source_contenu": "Dispositions relatives \u00e0 la cession du bail.",
        "$similarity": 0.91,
    }])
    fake.find_articles_by_metadata.return_value = []
    with patch("orchestration.adapters.astra_client.AstraDBAdapter", return_value=fake), patch(
        "orchestration.adapters.langflow_client.LangflowClient.run_document_agent"
    ) as agent:
        result = audit_legal_document(
            document_text="Bail commercial. R\u00e9siliation sans mise en demeure sous 24 heures.",
            language="fr",
        )
    assert result["status"] == "degraded"
    assert result["sources"] == []
    assert result["confidence"] == 0.0
    assert result["error"] == "NO_RELEVANT_LEGAL_SOURCE"
    assert agent.called is False


def test_mcp_verify_legal_citations():
    """Verify quality gate checks citations according to 'No Source, No Claim'."""
    # Valid citations
    res_valid = verify_legal_citations(
        question="Quels sont les droits de l'épouse ?",
        answer="Selon l'article 84 de la Moudawana, la mout'a est obligatoire.",
        claimed_sources=["مدونة الأسرة - المادة 84"],
    )
    assert res_valid["status"] == "VALIDATED"
    assert res_valid["confidence"] >= 0.9
    assert res_valid["requires_human_review"] is False

    # Empty citations -> rejected
    res_invalid = verify_legal_citations(
        question="Question sans source",
        answer="Réponse sans justification",
        claimed_sources=[],
    )
    assert res_invalid["status"] == "REJECTED_NO_SOURCES"
    assert res_invalid["requires_human_review"] is True


def test_mcp_client_adapter_invokes_tools():
    """Verify ALMoustacharMCPClient dispatches calls correctly."""
    client = ALMoustacharMCPClient(use_in_process=True)

    fake = _fake_astra(
        matches=[
            {
                "law_name": "Code du Travail",
                "article_number": "35",
                "domain_name_ar": "المادة الاجتماعية",
                "source_contenu": "Délai de préavis.",
                "$similarity": 0.9,
            }
        ]
    )

    # Search helper
    with patch("orchestration.adapters.astra_client.AstraDBAdapter", return_value=fake):
        search_res = client.search_laws("Délai de licenciement")
    assert "articles" in search_res
    assert search_res["results_count"] == 1

    # Inheritance helper
    inherit_res = client.calculate_inheritance(
        deceased_gender="M",
        total_assets=100000.0,
        num_wives_married=1,
    )
    assert inherit_res["is_valid"] is True

    # Citations helper
    cit_res = client.verify_citations(
        question="Q",
        answer="A",
        claimed_sources=["D.O.C - Article 230"],
    )
    assert cit_res["status"] == "VALIDATED"
