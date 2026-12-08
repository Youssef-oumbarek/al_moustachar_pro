# AL-MOUSTACHAR — TECHNICAL ARCHITECTURE

**Projet :** AL-MOUSTACHAR — Assistant Juridique Intelligent Marocain  
**Version :** 1.0  
**Statut :** Validé  
**Responsable :** Youssef Oumbarek (Technical Lead) & Antigravity  

---

## 1. Vue d'ensemble de l'architecture

AL-MOUSTACHAR est conçu selon une architecture multicouche découplée qui garantit l'extensibilité, la haute disponibilité et la traçabilité intégrale de chaque décision juridique :

```text
┌────────────────────────────────────────────────────────────────────────┐
│                        FRONTEND (React + TypeScript)                   │
│   • Chat bilingue RTL/LTR           • Visualiseur PDF & OCR            │
│   • Calculateur d'héritage          • Espace Human-in-the-Loop (HITL)  │
└──────────────────────────────────┬─────────────────────────────────────┘
                                   │ HTTPS / SSE / JSON
                                   ▼
┌────────────────────────────────────────────────────────────────────────┐
│                        GATEWAY BACKEND (FastAPI)                       │
│   • Authentification JWT            • Sessions éphémères (UUID)        │
│   • Validation Pydantic v2          • Contrôle d'accès & Quotas        │
└──────────────────────────────────┬─────────────────────────────────────┘
                                   │ Interopérabilité Python
                                   ▼
┌────────────────────────────────────────────────────────────────────────┐
│                  ORCHESTRATION CENTRALE (LangGraph)                    │
│   • Superviseur déterministe        • WorkflowState (Pydantic v2)      │
│   • PRAO (Perception-Action)        • Boucle auto-correction bornée    │
│   • Gestion d'erreurs (F-10)        • Interruption HITL                │
└──────────────┬───────────────────┴───────────────────┬─────────────────┘
               │ Invocation REST                       │ Data API
               ▼                                       ▼
┌───────────────────────────────┐       ┌────────────────────────────────┐
│   AGENTIC AI (Langflow 1.7)   │       │      DATASTAX ASTRA DB         │
│ • Legal Agent (RAG)           │       │ • legal_articles (Vector 1536) │
│ • Document Agent (OCR)        │       │ • faq_entries (Vector 1536)    │
│ • Inheritance Agent           │       │ • legal_documents (Metadata)   │
│ • Reflection Agent            │       │ • chat_sessions & messages     │
│ • Fallback Agent              │       │ • hitl_reviews & audit_logs    │
└──────────────┬────────────────┘       └────────────────────────────────┘
               │ OpenRouter API (sk-or-v1-...)
               ▼
┌────────────────────────────────────────────────────────────────────────┐
│                       FOURNISSEUR LLM (OpenRouter)                     │
│ • Anthropic Claude 3.5 Sonnet (Raisonnement & Synthèse légale)         │
│ • Google Gemini 2.5 Flash (Perception rapide & Vision multimodale)     │
│ • DeepSeek Chat V3 (Évaluation critique & Extraction)                  │
│ • Embeddings : Astra Vectorize / NVIDIA NV-Embed-QA (server-side)       │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Découpage fonctionnel des composants

### 2.1 Couche Présentation (Frontend)
- **Framework** : React 18+, TypeScript, Tailwind CSS, Lucide Icons.
- **RTL / LTR** : Basculement dynamique de direction pour le texte arabe (`dir="rtl"`, police Noto Sans Arabic) et français (`dir="ltr"`, police Inter).
- **Affichage des preuves** : Les articles légaux cités sont matérialisés par des cartes de référence interactives (titre du texte officiel, numéro d'article, extrait exact).

### 2.2 Couche API Gateway (Backend FastAPI)
- **Framework** : FastAPI (Python 3.12+), Uvicorn.
- **Sécurité** : JWT (HS256) pour les sessions d'administration et de revue humaine ; identifiants anonymes éphémères (UUID v4) pour les utilisateurs finaux.
- **Streaming** : Server-Sent Events (SSE) pour l'affichage fluide des réponses générées par les agents.

### 2.3 Couche Orchestration (LangGraph)
- **Moteur** : LangGraph StateGraph unifié.
- **États** : `WorkflowState` validé par Pydantic v2 (aucun champ inconnu toléré grâce à `extra="forbid"`).
- **Contrôle de boucle** : Borne dure `HARD_ITERATION_CAP = 5` et borne opérationnelle `MAX_ITERATIONS = 3` interdisant toute boucle infinie.

### 2.4 Couche Intelligence (Langflow & Agents)
- **Workflows** : Exportés sous forme de spécifications JSON Langflow v1.7.0.
- **Client** : Adaptateur `LangflowClient` avec timeout (30s) et reprise sur incident.

### 2.5 Couche Données (Astra DB)
- **Plateforme** : DataStax Astra DB Serverless.
- **Vector Search** : Métrique Cosine via Astra Vectorize (`$vectorize`, embeddings calculés côté Astra DB avec NVIDIA `NV-Embed-QA`).
- **Collections standard** : Stockage JSON NoSQL sans contrainte rigide pour les métadonnées de sessions et les pistes d'audit.
