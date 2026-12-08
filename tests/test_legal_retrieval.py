from unittest.mock import MagicMock
from unittest.mock import patch

import pytest

from orchestration.nodes.legal import (
    MOUDAWANA_LAW_FILTER,
    detect_legal_retrieval_scope,
    execute_rag_legal_agent,
    select_legal_evidence,
)
from orchestration.state import WorkflowState


@pytest.mark.parametrize(
    ("question", "expected_articles"),
    [
        ("Quelles sont les conditions du divorce pour discorde (Chikak) ?", ["94", "95", "96", "97"]),
        ("ما هي شروط وإجراءات التطليق للشقاق؟", ["94", "95", "96", "97"]),
        ("Comment demander le divorce par consentement mutuel ?", ["114"]),
        ("ما هي مسطرة الطلاق الاتفاقي؟", ["114"]),
        ("Explique le khul selon la Moudawana.", ["115", "116", "117", "118", "119", "120"]),
        ("ما هي أحكام الخلع في مدونة الأسرة؟", ["115", "116", "117", "118", "119", "120"]),
    ],
)
def test_moudawana_topic_detection_is_bilingual(question, expected_articles):
    law_filter, article_numbers = detect_legal_retrieval_scope(question)

    assert law_filter == MOUDAWANA_LAW_FILTER
    assert article_numbers == expected_articles


@pytest.mark.parametrize(
    ("question", "expected_articles"),
    [
        ("Moudawana, articles 94 à 97", ["94", "95", "96", "97"]),
        ("مدونة الأسرة، المواد ١١٤ إلى ١٢٠", [str(n) for n in range(114, 121)]),
        ("Article 94 du Code de la famille", ["94"]),
    ],
)
def test_article_reference_detection_supports_ranges_and_arabic_digits(question, expected_articles):
    law_filter, article_numbers = detect_legal_retrieval_scope(question)

    assert law_filter == MOUDAWANA_LAW_FILTER
    assert article_numbers == expected_articles


@pytest.mark.parametrize(
    ("question", "expected_articles"),
    [
        ("Divorce pour Chikak, quelle procédure ?", ["94", "95", "96", "97"]),
        ("ما هي مسطرة التطليق للشقاق؟", ["94", "95", "96", "97"]),
        ("Divorce par consentement mutuel", ["114"]),
        ("الطلاق بالتراضي", ["114"]),
        ("Procédure du khul", ["115", "116", "117", "118", "119", "120"]),
        ("أحكام الخلع", ["115", "116", "117", "118", "119", "120"]),
    ],
)
def test_rag_uses_scoped_wide_retrieval_and_topic_articles(
    monkeypatch, question, expected_articles
):
    fake_astra = MagicMock()
    # Include high-scoring unrelated Moudawana candidates to ensure topic- or
    # citation-matched articles win the final evidence selection.
    targeted = [
        {
            "_id": f"moudawana-{number}",
            "law_name": "مدونة الأسرة",
            "article_number": number,
            "source_contenu": f"Texte officiel article {number}",
            "$similarity": 0.7,
        }
        for number in expected_articles
    ]
    fake_astra.search_legal_articles.return_value = [
        {"_id": "irrelevant", "law_name": "مدونة الأسرة", "article_number": "98",
         "source_contenu": "Texte sans rapport", "$similarity": 0.99},
        *targeted,
    ]
    fake_llm = MagicMock()
    fake_llm.chat_completion.return_value = "Réponse fondée sur le corpus."
    monkeypatch.setattr(
        "orchestration.adapters.astra_client.AstraDBAdapter", lambda: fake_astra
    )
    monkeypatch.setattr(
        "orchestration.adapters.llm_client.LLMAdapter", lambda: fake_llm
    )

    result = execute_rag_legal_agent(
        WorkflowState(question=question, language="ar" if any("\u0600" <= c <= "\u06ff" for c in question) else "fr")
    )

    kwargs = fake_astra.search_legal_articles.call_args.kwargs
    assert kwargs["filter_dict"] == MOUDAWANA_LAW_FILTER
    assert kwargs["article_numbers"] == expected_articles
    assert kwargs["vector_limit"] == 12
    assert [source.rsplit(" ", 1)[-1] for source in result["sources"]] == expected_articles
    prompt = fake_llm.chat_completion.call_args.kwargs["messages"][0]["content"]
    assert "Texte officiel article" in prompt
    assert "Texte sans rapport" not in prompt


def test_select_legal_evidence_deduplicates_and_prioritizes_requested_articles():
    matches = [
        {"_id": "other", "law_name": "Code", "article_number": "8",
         "source_contenu": "Other", "$similarity": 0.99},
        {"_id": "wanted", "law_name": "Moudawana", "article_number": "94",
         "source_contenu": "Wanted", "$similarity": 0.7},
        {"_id": "wanted", "law_name": "Moudawana", "article_number": "94",
         "source_contenu": "Duplicate", "$similarity": 0.8},
    ]

    result = select_legal_evidence(matches, ["94"], limit=2)

    assert [item["_id"] for item in result] == ["wanted"]
    assert result[0]["$similarity"] == 0.8


def test_astra_combines_exact_metadata_and_vector_results_without_duplicates():
    from orchestration.adapters.astra_client import AstraDBAdapter

    adapter = AstraDBAdapter.__new__(AstraDBAdapter)
    vector_doc = {
        "_id": "article-94", "law_name": "مدونة الأسرة", "article_number": "94",
        "source_contenu": "Chikak", "$similarity": 0.81,
    }
    other_doc = {
        "_id": "article-96", "law_name": "مدونة الأسرة", "article_number": "96",
        "source_contenu": "Arbitrage", "$similarity": 0.76,
    }
    with patch.object(adapter, "vectorize_search_articles", return_value=[vector_doc, other_doc]) as vector, patch.object(
        adapter, "find_articles_by_metadata", return_value=[{k: v for k, v in vector_doc.items() if k != "$similarity"}]
    ) as metadata:
        results = adapter.search_legal_articles(
            "chikak", filter_dict=MOUDAWANA_LAW_FILTER,
            article_numbers=["94", "96", "94"], vector_limit=12,
        )

    vector.assert_called_once_with(
        query_text="chikak", limit=12, filter_dict=MOUDAWANA_LAW_FILTER
    )
    assert [call.args[0] for call in metadata.call_args_list] == [
        {"law_name": "مدونة الأسرة", "article_number": "94"},
        {"law_name": "مدونة الأسرة", "article_number": "96"},
    ]
    assert [item["article_number"] for item in results] == ["94", "96"]
    assert results[0]["$similarity"] == 0.81
