# AL-MOUSTACHAR — ASTRA DB DATA MODEL

**Projet :** AL-MOUSTACHAR — Assistant Juridique Intelligent Marocain  
**Base de données :** DataStax Astra DB (Serverless Data API)  
**Région :** `us-east-2`  
**Keyspace :** `default_keyspace`  
**Statut :** Collections créées et actives  

---

## 1. Inventaire des collections créées

| Nom de collection | Mode d'indexation | Rôle fonctionnel |
|---|---|---|
| `legal_articles_vectorize` | **Astra Vectorize (Cosinus)** | Index des 14 417 articles de lois ; l'embedding est calculé côté Astra DB. |
| `faq_entries_vectorize` | **Astra Vectorize (Cosinus)** | Index des 2 840 questions-réponses administratives ; embedding côté Astra DB. |
| `legal_articles` / `faq_entries` | Vectoriel historique (1536 dim, Cosine) | Anciennes collections client-side conservées en lecture seule pour rollback. |
| `legal_documents` | Documentaire standard | Métadonnées de chaque texte légal (nom officiel, type, chemin, version). |
| `chat_sessions` | Documentaire standard | Métadonnées de conversation et langue préférée. |
| `chat_messages` | Documentaire standard | Historique complet des messages, agents appelés, sources et scores. |
| `hitl_reviews` | Documentaire standard | File d'attente pour la revue par un juriste humain. |
| `audit_logs` | Documentaire standard | Traces d'audit immuables pour la sécurité et la conformité. |

---

## 2. Schémas des documents par collection

### 2.1 Collection `legal_articles_vectorize` (Astra Vectorize)

```json
{
  "_id": "art_famille_moudawana_78",
  "$vectorize": "مدونة الأسرة - المادة 78\nالطلاق حل ميثاق الزوجية يمارس من طرف الزوج أو الزوجة كل بحسب شروطه تحت مراقبة القضاء وطبقا لأحكام هذه المدونة.",
  "document_id": "doc_moudawana_2004",
  "domain_slug": "famille",
  "domain_name_ar": "المادة الأسرية",
  "law_name": "مدونة الأسرة",
  "law_number": "70.03",
  "article_number": "78",
  "reference_original": "المادة 78",
  "source_contenu": "الطلاق حل ميثاق الزوجية يمارس من طرف الزوج أو الزوجة كل بحسب شروطه تحت مراقبة القضاء وطبقا لأحكام هذه المدونة.",
  "content_normalized": "الطلاق حل ميثاق الزوجية يمارس من طرف الزوج أو الزوجة...",
  "language": "ar",
  "source_file": "المادة الأسرية/مدونة الأسرة.json",
  "source_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
}
```

### 2.2 Collection `faq_entries_vectorize` (Astra Vectorize)

```json
{
  "_id": "faq_rec_1042",
  "$vectorize": "البطاقة الوطنية للتعريف الإلكترونية : ما هي الوثائق المطلوبة لتجديد البطاقة الوطنية ؟\nيجب الإدلاء بطلب التجديد...",
  "categorie": "البطاقة الوطنية للتعريف الإلكترونية",
  "question": "ما هي الوثائق المطلوبة لتجديد البطاقة الوطنية ؟",
  "reponse": "يجب الإدلاء بطلب التجديد، البطاقة القديمة، شهادة الإقامة، وصور فوتوغرافية حديثة...",
  "source": "Portail national des services consulaires et administratifs",
  "language": "ar"
}
```

> **Limites d'ingestion Astra Vectorize**
> - Le texte envoyé à `$vectorize` est limité à 480 caractères pour rester sous la limite de 512 tokens de NVIDIA `NV-Embed-QA`. Le corps complet reste dans `source_contenu` / `reponse`.
> - Les valeurs indexées dépassant 8 000 octets sont tronquées et marquées `content_truncated: true` (le fichier source JSON reste la référence).

### 2.3 Collection `hitl_reviews`

```json
{
  "_id": "rev_uuid_9981",
  "session_id": "sess_uuid_1234",
  "request_id": "req_uuid_5678",
  "trigger_reason": "INHERITANCE_COMPLEX_SCENARIO",
  "user_question": "تقاسم تركة مع وجود جدة وبنتين وإخوة لأب",
  "proposed_answer": "...",
  "status": "pending",
  "reviewed_by": null,
  "decision": null,
  "jurist_comment": null,
  "created_at": "2026-11-20T16:35:00Z",
  "resolved_at": null
}
```

### 2.4 Collection `audit_logs`

```json
{
  "_id": "aud_01jk982",
  "timestamp": "2026-11-20T16:38:00Z",
  "event_type": "COLLECTION_INIT",
  "payload": {
    "keyspace": "default_keyspace",
    "collections_count": 7
  }
}
```
