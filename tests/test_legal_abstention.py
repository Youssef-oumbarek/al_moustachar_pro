from unittest.mock import MagicMock
from unittest.mock import patch

import pytest

from backend.auth import TokenData
from backend.routes.chat import ChatRequest, handle_chat_message
from orchestration.nodes.legal import execute_rag_legal_agent, is_legal_abstention
from orchestration.nodes.reflection import reflection_node
from orchestration.state import WorkflowState, WorkflowStatus


@pytest.mark.parametrize(
    "answer",
    [
        "Les textes juridiques officiels fournis sont insuffisants pour répondre.",
        "Il est impossible de répondre avec les sources disponibles.",
        "المعلومات غير كافية للإجابة عن السؤال.",
        "لا يمكن تحديد الحكم اعتماداً على النصوص المتاحة.",
    ],
)
def test_legal_abstention_detection_french_and_arabic(answer):
    assert is_legal_abstention(answer) is True


@pytest.mark.parametrize(
    ("language", "answer"),
    [
        ("fr", "Les textes juridiques officiels fournis sont insuffisants pour répondre."),
        ("fr", "Je ne peux pas répondre sans source officielle."),
        ("ar", "المعلومات غير كافية للإجابة عن السؤال."),
        ("ar", "لا يمكن تحديد الحكم اعتماداً على النصوص المتاحة."),
    ],
)
def test_rag_abstention_caps_confidence_and_requires_review(
    monkeypatch, language, answer
):
    fake_astra = MagicMock()
    fake_astra.search_legal_articles.return_value = [
        {
            "_id": "moudawana-94",
            "law_name": "مدونة الأسرة",
            "article_number": "94",
            "source_contenu": "Official legal text.",
            "$similarity": 0.82,
        }
    ]
    fake_llm = MagicMock()
    fake_llm.chat_completion.return_value = answer
    monkeypatch.setattr(
        "orchestration.adapters.astra_client.AstraDBAdapter", lambda: fake_astra
    )
    monkeypatch.setattr(
        "orchestration.adapters.llm_client.LLMAdapter", lambda: fake_llm
    )

    result = execute_rag_legal_agent(
        WorkflowState(question="Question de divorce", language=language)
    )

    assert result["status"] == "degraded"
    assert result["abstention_detected"] is True
    assert result["requires_human_review"] is True
    assert result["confidence"] <= 0.35


def test_rag_with_no_selected_article_abstains_without_calling_llm(monkeypatch):
    fake_astra = MagicMock()
    fake_astra.search_legal_articles.return_value = []
    fake_llm = MagicMock()
    monkeypatch.setattr(
        "orchestration.adapters.astra_client.AstraDBAdapter", lambda: fake_astra
    )
    monkeypatch.setattr(
        "orchestration.adapters.llm_client.LLMAdapter", lambda: fake_llm
    )

    result = execute_rag_legal_agent(
        WorkflowState(question="Question sans source", language="fr")
    )

    assert result["answer"] is None
    assert result["sources"] == []
    assert result["confidence"] == 0.0
    assert result["status"] == "degraded"
    assert result["requires_human_review"] is True
    fake_llm.chat_completion.assert_not_called()


@pytest.mark.parametrize(
    "answer",
    [
        "Impossible de répondre avec les textes fournis.",
        "لا يمكن تحديد الحكم من النصوص المتاحة.",
    ],
)
def test_reflection_forces_review_for_abstention_without_llm_approval(answer):
    class StateWithContext(WorkflowState):
        context: dict = {}

    state = StateWithContext(
        question="Question juridique",
        confidence=0.82,
        context={
            "use_agentic_reflection": True,
            "candidate_answer": answer,
            "candidate_sources": ["Moudawana - article 94"],
            "candidate_confidence": 0.82,
        },
    )
    with patch("orchestration.adapters.llm_client.LLMAdapter") as llm:
        result = reflection_node(state)

    assert result["confidence"] <= 0.35
    assert result["requires_human_review"] is True
    assert result["status"] == WorkflowStatus.NEEDS_REVIEW.value
    assert result["abstention_detected"] is True
    llm.return_value.chat_completion.assert_not_called()


@pytest.mark.parametrize(
    ("language", "answer"),
    [
        ("fr", "Les textes juridiques officiels fournis sont insuffisants."),
        ("ar", "المعلومات غير كافية ولا يمكن تحديد الحكم."),
    ],
)
def test_chat_response_marks_abstention_degraded_and_human_review(
    monkeypatch, language, answer
):
    fake_astra = MagicMock()
    fake_astra.get_collection.return_value.find.return_value = []
    monkeypatch.setattr("backend.routes.chat.AstraDBAdapter", lambda: fake_astra)
    monkeypatch.setattr(
        "backend.routes.chat.detect_intent", lambda _question: "legal_question"
    )
    monkeypatch.setattr(
        "backend.routes.chat.execute_rag_legal_agent",
        lambda _state: {
            "answer": answer,
            "sources": ["Moudawana - article 94"],
            "confidence": 0.82,
        },
    )

    response = handle_chat_message(
        ChatRequest(question="Question juridique", language=language),
        TokenData(user_id="test-user", email="test@example.local"),
    )

    assert response.status == "degraded"
    assert response.confidence <= 0.35
    assert response.requires_human_review is True


def test_chat_without_retained_sources_overrides_high_confidence(monkeypatch):
    fake_astra = MagicMock()
    fake_astra.get_collection.return_value.find.return_value = []
    monkeypatch.setattr("backend.routes.chat.AstraDBAdapter", lambda: fake_astra)
    monkeypatch.setattr(
        "backend.routes.chat.detect_intent", lambda _question: "legal_question"
    )
    monkeypatch.setattr(
        "backend.routes.chat.execute_rag_legal_agent",
        lambda _state: {
            "answer": "Réponse provisoire sans référence vérifiable.",
            "sources": [],
            "confidence": 0.82,
        },
    )

    response = handle_chat_message(
        ChatRequest(question="Question juridique", language="fr"),
        TokenData(user_id="test-user", email="test@example.local"),
    )

    assert response.status == "degraded"
    assert response.confidence <= 0.35
    assert response.requires_human_review is True
