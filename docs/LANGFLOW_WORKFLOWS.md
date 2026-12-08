# AL-MOUSTACHAR — LANGFLOW WORKFLOWS

**Projet :** AL-MOUSTACHAR — Assistant Juridique Intelligent Marocain  
**Version :** 1.0  
**Format de flow :** Langflow v1.7.0 JSON  

---

## 1. Principes de conception des workflows Langflow

Conformément au modèle architectural validé (`Agentic_RAG_ABA_Technology`), les agents unitaires AL-MOUSTACHAR sont implémentés sous forme de workflows graphiques Langflow v1.7.0 exportables en JSON :

1. **Reproductibilité** : Chaque flow possède son fichier JSON versionné dans `agents/<nom_agent>/flow.json`.
2. **Modularité** : Chaque workflow est exécutable et testable indépendamment via l'API REST de Langflow (`POST /api/v1/run/{flow_id}`).
3. **Sécurité des secrets** : Aucune clé d'API (OpenRouter, Astra DB) n'est écrite en clair dans les exports JSON ; les variables sont injectées via l'environnement du runtime.

---

## 2. Décomposition des workflows unitaires

### 2.1 Workflow Legal Agent (`agents/legal_agent/flow.json`)

```mermaid
flowchart LR
    ChatIn["ChatInput"] --> PlannerPrompt["PromptTemplate: Query Planner"]
    PlannerPrompt --> PlannerLLM["OpenRouter: Gemini 2.5 Flash"]
    
    PlannerLLM --> AstraRetriever["AstraDB Vector Component (legal_articles)"]
    ChatIn --> AstraRetriever
    
    AstraRetriever --> EvaluatorPrompt["PromptTemplate: RAG Verifier"]
    PlannerLLM --> EvaluatorPrompt
    EvaluatorPrompt --> EvaluatorLLM["OpenRouter: DeepSeek V3"]
    
    EvaluatorLLM --> SynthPrompt["PromptTemplate: Legal Synthesizer"]
    AstraRetriever --> SynthPrompt
    SynthPrompt --> SynthLLM["OpenRouter: Claude 3.5 Sonnet"]
    SynthLLM --> ChatOut["ChatOutput"]
```

- **Nœud 1 (ChatInput)** : Réception de la question bilingue et du `session_id`.
- **Nœud 2 (Query Planner)** : Décompose la question en mots-clés juridiques (termes arabes / français, références de lois potentielles).
- **Nœud 3 (AstraDB Component)** : Interroge la collection vectorielle `legal_articles` (top 4 articles pertinents, distance cosine).
- **Nœud 4 (Evaluator)** : Analyse si les articles extraits répondent intégralement à la question.
- **Nœud 5 (Synthesizer)** : Génère la synthèse formelle en citant les articles sous la forme `[Nom de la loi - Numéro d'article]`.
- **Nœud 6 (ChatOutput)** : Renvoie la réponse avec le bloc de traçabilité.

### 2.2 Workflow Document Agent (`agents/document_agent/flow.json`)

- **Nœud 1 (FileInput)** : Réception du document utilisateur (PDF ou image JPEG/PNG).
- **Nœud 2 (Vision LLM / OCR)** : Extraction du texte page par page avec détection de la mise en page (titres, signatures, clauses contractuelles).
- **Nœud 3 (Risk & Clause Extractor)** : Identification des clauses clés (durée, résiliation, pénalités, juridiction compétente).
- **Nœud 4 (Output Structuré)** : Génération du JSON final avec indicateur de confiance OCR.

### 2.3 Workflow Reflection Evaluator (`agents/reflection_agent/flow.json`)

- **Nœud 1 (Input)** : Reçoit `(question, sources_retrouvées, réponse_proposée)`.
- **Nœud 2 (Check Triad)** : Évalue les 3 métriques :
  - *Context Relevance* (le contexte est-il lié à la question ?)
  - *Groundedness* (la réponse est-elle 100 % déduite du contexte ?)
  - *Answer Relevance* (la réponse répond-elle précisément à la question ?)
- **Nœud 3 (Verdict)** : Retourne un objet JSON de décision (`score: float`, `status: "VALIDATED" | "RETRY" | "ABSTAIN"`).

---

## 3. Format d'intégration et variables dynamiques (Tweaks)

L'adaptateur [orchestration/adapters/langflow_client.py](file:///c:/Users/youss/OneDrive/Bureau/Projet_fin_formation/orchestration/adapters/langflow_client.py) communique avec ces workflows en passant des ajustements dynamiques :

```json
{
  "tweaks": {
    "AstraDB-Retriever": {
      "collection_name": "legal_articles",
      "limit": 4
    },
    "OpenRouter-SynthesizerLLM": {
      "temperature": 0.1,
      "model_name": "anthropic/claude-3.5-sonnet"
    }
  }
}
```
