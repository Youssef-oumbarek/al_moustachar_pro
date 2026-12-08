# AL-MOUSTACHAR — API SPECIFICATION (OpenAPI / REST)

**Projet :** AL-MOUSTACHAR — Assistant Juridique Intelligent Marocain  
**Framework Backend :** FastAPI (Python 3.12)  
**Préfixe global :** `/api/v1`  

---

## 1. Endpoints publics & Consultation

### `POST /api/v1/chat`
Invoque l'orchestrateur LangGraph pour traiter une question ou poursuivre une session.

- **Request Body** :
  ```json
  {
    "question": "Quelles sont les conditions du divorce judiciaire pour discorde (Chikak) ?",
    "session_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
    "language": "fr"
  }
  ```
- **Response (200 OK)** :
  ```json
  {
    "session_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
    "language": "fr",
    "intent": "legal_question",
    "selected_agent": "legal_agent",
    "status": "completed",
    "final_answer": "Selon l'article 78 de la Moudawana...",
    "sources": [
      {
        "document_id": "doc_moudawana_2004",
        "document_title": "Code de la Famille (Moudawana)",
        "article_reference": "المادة 78",
        "content_excerpt": "الطلاق حل ميثاق الزوجية يمارس من طرف الزوج أو الزوجة...",
        "language": "ar"
      }
    ],
    "requires_human_review": false,
    "confidence": 0.94
  }
  ```

---

## 2. Endpoints Documents & OCR

### `POST /api/v1/documents/upload`
Téléversement d'un document PDF ou d'une image scannée pour analyse.

- **Request** : `multipart/form-data` avec champ `file` (max 10 Mo, extensions autorisées: `.pdf`, `.png`, `.jpg`, `.jpeg`).
- **Response (202 Accepted)** :
  ```json
  {
    "document_id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
    "filename": "contrat_bail_commercial.pdf",
    "status": "processing",
    "ocr_quality_score": null
  }
  ```

### `GET /api/v1/documents/{document_id}`
Consultation de l'état d'extraction et des clauses repérées.

---

## 3. Endpoints Human-in-the-Loop (HITL)

### `GET /api/v1/reviews/pending`
Liste des requêtes en attente de validation juridique par un juriste habilité.

### `POST /api/v1/reviews/{review_id}/decide`
Enregistre la décision du juriste.
- **Request Body** :
  ```json
  {
    "decision": "approved",
    "jurist_comment": "Vérification effectuée auprès du Bulletin Officiel n° 5184.",
    "reviewed_by": "juriste_oumbarek"
  }
  ```

---

## 4. Endpoints Santé & Métriques

### `GET /api/v1/health`
Contrôle de santé du backend, d'Astra DB et de Langflow.
