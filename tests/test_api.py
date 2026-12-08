"""Integration & unit tests for AL-MOUSTACHAR FastAPI backend."""

import asyncio
import httpx
import pytest
from unittest.mock import MagicMock, patch
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from backend.database import Base, get_db
from backend.main import app
from orchestration.adapters.openrouter_client import OpenRouterAPIError


class LocalAPIClient:
    def request(self, method, path, **kwargs):
        async def send():
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://test.local") as client:
                return await client.request(method, path, **kwargs)

        return asyncio.run(send())

    def get(self, path, **kwargs):
        return self.request("GET", path, **kwargs)

    def post(self, path, **kwargs):
        return self.request("POST", path, **kwargs)


@pytest.fixture()
def client(tmp_path):
    """Run API requests in process with isolated SQLite and simulated providers."""
    with patch("orchestration.adapters.astra_client.AstraDBAdapter.__init__", return_value=None), \
         patch("orchestration.adapters.astra_client.AstraDBAdapter.ping") as mock_ping, \
         patch("orchestration.adapters.astra_client.AstraDBAdapter.get_collection") as mock_col, \
         patch("orchestration.adapters.astra_client.AstraDBAdapter.log_audit_event") as mock_audit, \
         patch("backend.routes.chat.AstraDBAdapter") as mock_chat_astra, \
         patch("backend.routes.health.AstraDBAdapter") as mock_health_astra, \
         patch("backend.routes.documents.execute_live_document_analysis") as mock_doc_analysis, \
         patch("orchestration.adapters.openrouter_client.OpenRouterAdapter.chat_completion") as mock_chat, \
         patch("orchestration.adapters.llm_client.LLMAdapter.chat_completion") as mock_llm, \
         patch("orchestration.adapters.openrouter_client.OpenRouterAdapter.extract_text_from_image") as mock_ocr, \
         patch("orchestration.adapters.langflow_client.LangflowClient.run_legal_agent", return_value={"text": "", "raw": {}}), \
         patch("orchestration.adapters.langflow_client.LangflowClient.run_reflection_agent", return_value={"text": "", "raw": {}}), \
         patch("orchestration.adapters.langflow_client.LangflowClient.run_fallback_agent", return_value={"text": "", "raw": {}}), \
         patch("orchestration.adapters.langflow_client.LangflowClient.run_inheritance_agent", return_value={"text": "", "raw": {}}):

        mock_ping.return_value = {"status": "connected", "collections": ["legal_articles", "faq_entries"]}
        fake_collection = MagicMock()
        fake_collection.insert_one.return_value = MagicMock(inserted_id="doc_123")
        fake_collection.find.return_value = [
            {
                "_id": "rev_001",
                "session_id": "ses_001",
                "question": "Question de test juriste",
                "language": "fr",
                "candidate_answer": "Réponse candidate",
                "confidence": 0.5,
                "created_at": "2026-11-21T12:00:00Z",
            }
        ]
        mock_col.return_value = fake_collection
        mock_chat_astra.return_value.get_collection.return_value = fake_collection
        mock_health_astra.return_value.ping.return_value = {"status": "connected", "collections": ["legal_articles"]}
        mock_audit.return_value = "audit_123"
        mock_chat.return_value = "Analyse juridique: Contrat valide."
        mock_llm.return_value = '{"requires_human_review": false, "reason": "Sources suffisantes."}'
        mock_ocr.return_value = "Texte extrait par OCR de l'acte juridique."
        mock_doc_analysis.return_value = {
            "answer": "Analyse juridique: Contrat valide au regard du D.O.C marocain.",
            "sources": ["Droit des Obligations et des Contrats (D.O.C)"],
            "confidence": 0.95,
        }
        engine = create_engine(f"sqlite:///{(tmp_path / 'api.sqlite').as_posix()}")
        Base.metadata.create_all(engine)

        def isolated_db():
            with Session(engine) as session:
                yield session

        app.dependency_overrides[get_db] = isolated_db
        try:
            yield LocalAPIClient()
        finally:
            app.dependency_overrides.pop(get_db, None)
            engine.dispose()


def test_root_endpoint(client):
    res = client.get("/")
    assert res.status_code == 200
    assert "AL-MOUSTACHAR" in res.json()["message"]


def test_health_endpoint(client):
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert "services" in data


def test_auth_login_success(client):
    payload = {
        "email": "juriste@almoustachar.ma",
        "password": "Juriste2026!",
    }
    res = client.post("/api/v1/auth/login", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert "access_token" in data
    assert data["role"] == "juriste"


def test_auth_login_invalid_password(client):
    payload = {
        "email": "juriste@almoustachar.ma",
        "password": "WrongPassword!",
    }
    res = client.post("/api/v1/auth/login", json=payload)
    assert res.status_code == 401


def test_inheritance_calculation_endpoint(client):
    payload = {
        "deceased_gender": "M",
        "total_assets": 240000.0,
        "debts": 0.0,
        "num_wives_married": 1,
        "num_sons": 2,
        "num_daughters": 1,
        "has_father": True,
        "has_mother": True,
    }
    res = client.post("/api/v1/inheritance/calculate", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["problem_base"] == 24
    assert data["net_estate"] == 240000.0
    assert len(data["heir_shares"]) == 6


def test_chat_fallback_for_general_question(client):
    payload = {
        "question": "???",
        "language": "fr",
        "use_rag": False,
    }
    res = client.post("/api/v1/chat", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["selected_agent"] == "fallback_agent"
    assert "Je n'ai pas reconnu votre demande" in data["final_answer"]


def test_chat_rag_failure_returns_localized_service_error_and_logs(client, caplog):
    with patch(
        "backend.routes.chat.execute_rag_legal_agent",
        side_effect=OpenRouterAPIError(
            "OpenRouter embeddings request failed with HTTP 402: payment required; add credits or enable billing."
        ),
    ):
        with caplog.at_level("ERROR", logger="backend.routes.chat"):
            res = client.post(
                "/api/v1/chat",
                json={"question": "Effets de la clause résolutoire dans un bail commercial ?", "language": "fr"},
            )

    assert res.status_code == 503
    assert "temporairement indisponible" in res.json()["detail"]
    assert "HTTP 402" not in res.text
    assert "Legal chat RAG failed" in caplog.text
    assert "HTTP 402" in caplog.text
    assert "add credits or enable billing" in caplog.text


def test_chat_rag_failure_error_is_arabic_when_requested(client):
    with patch(
        "backend.routes.chat.execute_rag_legal_agent",
        side_effect=RuntimeError("upstream provider unavailable"),
    ):
        res = client.post(
            "/api/v1/chat",
            json={"question": "ما آثار الشرط الفاسخ في عقد الكراء التجاري؟", "language": "ar"},
        )

    assert res.status_code == 503
    assert "الخدمة القانونية" in res.json()["detail"]


def test_chat_no_rag_evidence_returns_degraded_status(client):
    with patch(
        "backend.routes.chat.execute_rag_legal_agent",
        return_value={"answer": None, "sources": [], "confidence": 0.0},
    ):
        res = client.post(
            "/api/v1/chat",
            json={"question": "Effets de la clause résolutoire dans un bail commercial ?", "language": "fr"},
        )

    assert res.status_code == 200
    assert res.json()["status"] == "degraded"
    assert "pas trouvé de texte juridique pertinent" in res.json()["final_answer"]
    assert res.json()["sources"] == []


def test_document_text_analysis(client):
    payload = {
        "text": "Contrat de travail à durée indéterminée (CDI) signé à Rabat le 1er janvier 2026.",
        "language": "fr",
        "title": "CDI Marocain",
    }
    res = client.post("/api/v1/documents/analyze-text", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["filename"] == "CDI Marocain"
    assert "Analyse juridique" in data["analysis"]


def test_document_upload_text_file(client):
    files = {"file": ("contrat_bail.txt", b"Contrat de bail commercial au Maroc pour 3 ans", "text/plain")}
    data = {"language": "fr"}
    res = client.post("/api/v1/documents/upload", files=files, data=data)
    assert res.status_code == 200
    res_data = res.json()
    assert res_data["filename"] == "contrat_bail.txt"
    assert "Analyse juridique" in res_data["analysis"]


def test_document_upload_image_file(client):
    fake_png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 30
    files = {"file": ("acte_scanne.png", fake_png, "image/png")}
    data = {"language": "fr"}
    res = client.post("/api/v1/documents/upload", files=files, data=data)
    assert res.status_code == 200
    res_data = res.json()
    assert res_data["filename"] == "acte_scanne.png"
    assert "Analyse juridique" in res_data["analysis"]



def test_reviews_unauthorized_for_anonymous(client):
    res = client.get("/api/v1/reviews/pending")
    # Anonymous users cannot view jurist review portal
    assert res.status_code == 403


def test_reviews_authorized_for_jurist(client):
    # Login as jurist
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "juriste@almoustachar.ma", "password": "Juriste2026!"},
    )
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Access pending reviews
    res = client.get("/api/v1/reviews/pending", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data, list)
    assert len(data) > 0

    # Submit decision
    decide_res = client.post(
        f"/api/v1/reviews/{data[0]['review_id']}/decide",
        headers=headers,
        json={
            "decision": "approved",
            "jurist_comment": "Validé selon les dispositions de la Moudawana.",
        },
    )
    assert decide_res.status_code == 200
    assert decide_res.json()["status"] == "success"


def test_avocat_demo_login_maps_to_lawyer_privileges(client):
    res = client.post(
        "/api/v1/auth/login",
        json={"email": "avocat@almoustachar.ma", "password": "Avocat2026!"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["role"] == "juriste"

    me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {data['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["role"] == "juriste"

    reviews = client.get(
        "/api/v1/reviews/pending",
        headers={"Authorization": f"Bearer {data['access_token']}"},
    )
    assert reviews.status_code == 200


def test_citizen_cannot_access_lawyer_review_portal(client):
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "citoyen@almoustachar.ma", "password": "Password123!"},
    )
    assert login_res.status_code == 200
    assert login_res.json()["role"] == "citoyen"

    res = client.get(
        "/api/v1/reviews/pending",
        headers={"Authorization": f"Bearer {login_res.json()['access_token']}"},
    )
    assert res.status_code == 403
