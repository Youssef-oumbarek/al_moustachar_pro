# AL-MOUSTACHAR — AGENT CONTRACTS

**Projet :** AL-MOUSTACHAR — Assistant Juridique Intelligent Marocain  
**Version :** 1.0  
**Statut :** Contrat Formel Équipe  

---

## 1. Contrat d'invocation LangGraph ↔ Agents Langflow

Chaque agent Langflow doit honorer le contrat d'échange JSON suivant :

### 1.1 Entrée requise (Payload d'invocation)

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "AgentInputPayload",
  "type": "object",
  "required": ["request_id", "session_id", "question", "language"],
  "properties": {
    "request_id": { "type": "string", "format": "uuid" },
    "session_id": { "type": "string", "format": "uuid" },
    "question": { "type": "string", "minLength": 1 },
    "language": { "type": "string", "enum": ["ar", "fr"] },
    "context": { "type": "object" },
    "metadata": { "type": "object" }
  },
  "additionalProperties": false
}
```

### 1.2 Sortie requise (Payload de réponse d'agent)

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "AgentOutputPayload",
  "type": "object",
  "required": ["agent", "status", "answer", "sources", "confidence", "requires_human_review"],
  "properties": {
    "agent": {
      "type": "string",
      "enum": ["legal_agent", "document_agent", "inheritance_calculator", "fallback"]
    },
    "status": {
      "type": "string",
      "enum": ["queued", "processing", "completed", "needs_review", "failed", "timeout"]
    },
    "answer": { "type": ["string", "null"] },
    "sources": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["document_id", "article_reference", "content_excerpt"],
        "properties": {
          "document_id": { "type": "string" },
          "document_title": { "type": ["string", "null"] },
          "article_reference": { "type": "string" },
          "content_excerpt": { "type": "string" },
          "language": { "type": ["string", "null"], "enum": ["ar", "fr", null] },
          "source_url": { "type": ["string", "null"] }
        }
      }
    },
    "confidence": { "type": "number", "minimum": 0.0, "maximum": 1.0 },
    "requires_human_review": { "type": "boolean" },
    "error": { "type": ["string", "null"] }
  },
  "additionalProperties": false
}
```

---

## 2. Contrat Gateway FastAPI ↔ LangGraph

Le schéma d'invocation depuis l'API FastAPI correspond au schéma validé [contracts/graph_invocation.schema.json](file:///c:/Users/youss/OneDrive/Bureau/Projet_fin_formation/contracts/graph_invocation.schema.json) :
- **Entrée** : `question` (str, obligatoire), `session_id` (str, facultatif), `language` (str, facultatif).
- **Sortie** : `session_id`, `language`, `intent`, `selected_agent`, `status` (`WorkflowStatus`), `final_answer`, `sources`, `errors`, `requires_human_review`.
