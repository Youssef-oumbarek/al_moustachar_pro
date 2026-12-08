# AL-MOUSTACHAR — IMPLEMENTATION MASTER PLAN

**Projet :** AL-MOUSTACHAR — Assistant Juridique Intelligent Marocain  
**Version :** 1.0  
**Statut :** En cours d'exécution  

---

## 1. Feuille de route opérationnelle (Phases 0 à 9)

```mermaid
gantt
    title AL-MOUSTACHAR Master Plan d'Implémentation
    dateFormat  YYYY-MM-DD
    section Cadrage & Socle
    Phase 0 : Audit & Validation Master Plan :done, p0, 2026-11-17, 2026-11-20
    Phase 1 : Architecture modulaire & Contrats :active, p1, 2026-11-20, 2026-11-21
    section Données & RAG
    Phase 2 : Astra DB Collections & Schemas :done, p2, 2026-11-20, 2026-11-20
    Phase 3 : Pipeline Ingestion JSON & Embeddings :p3, 2026-11-21, 2026-11-22
    section Agents & Orchestration
    Phase 4 : Workflows Langflow JSON :p4, 2026-11-22, 2026-11-23
    Phase 5 : Orchestration LangGraph & Adaptateurs :p5, 2026-11-23, 2026-11-24
    section Applications & Interface
    Phase 6 : Backend FastAPI :p6, 2026-11-24, 2026-11-25
    Phase 7 : Frontend React/TypeScript :p7, 2026-11-25, 2026-11-26
    section Qualité & Industrialisation
    Phase 8 : Évaluation RAG & Tests Sécurité :p8, 2026-11-26, 2026-11-27
    Phase 9 : Dockerisation & Préparation Cloud :p9, 2026-11-27, 2026-11-28
```

---

## 2. Détail des jalons et critères d'acceptation

### Phase 0 : Audit, Inventaire et Validation (TERMINÉE)
- [x] Audit complet des 211 fichiers JSON du corpus.
- [x] Identification des 399 articles réels de la Moudawana et détection des coquilles `contenو`.
- [x] Examen de la vidéo `demo_PFF.mp4` et des flux UX de référence.
- [x] Validation des 80 tests unitaires d'orchestration existants.

### Phase 1 : Architecture Modulaire et Contrats d'Intégration (EN COURS)
- [x] Création des 16 livrables techniques formels dans `docs/`.
- [x] Rédaction et validation des schémas Pydantic et JSON d'échange d'agents.
- [x] Découpage de l'orchestration en sous-modules (`nodes/`, `adapters/`, `policies/`).

### Phase 2 : Modèle Astra DB et Initialisation (TERMINÉE)
- [x] Établissement de la connexion sécurisée Astra DB Data API (`us-east-2`).
- [x] Création effective des 7 collections (2 vectorielles : `legal_articles`, `faq_entries` ; 5 documentaires : `legal_documents`, `chat_sessions`, `chat_messages`, `hitl_reviews`, `audit_logs`).
- [x] Tests unitaires des adaptateurs passants (85 tests au total).

### Phase 3 : Pipeline d'ingestion du corpus JSON & Vectorisation
- [ ] Extraction de l'archive `AL-MOUSTACHAR_DATA.zip`.
- [ ] Pipeline Python idempotent avec normalisation à la volée.
- [x] Génération des embeddings via Astra Vectorize (`NV-Embed-QA`) — plus aucun appel OpenRouter `/embeddings`.
- [ ] Rapport d'ingestion automatisé consignant les métadonnées et anomalies.

### Phase 4 : Workflows Langflow v1.7.0
- [ ] `legal_agent_flow.json` : Flow de consultation bilingue avec recherche hybride.
- [ ] `document_agent_flow.json` : Flow multimodal d'analyse de documents.
- [ ] `inheritance_agent_flow.json` : Flow successoral explicatif avec règles malékites.
- [ ] `reflection_evaluator_flow.json` : Flow de contrôle qualité (RAG Triad).

### Phase 5 : Orchestration LangGraph
- [ ] Câblage des adaptateurs `LangflowClient` et `AstraDBAdapter`.
- [ ] Implémentation de la boucle de réflexion avec maximum 3 itérations.
- [ ] Gestion des interruptions Human-in-the-Loop (`interrupt_before`).

### Phase 6 : Backend FastAPI
- [ ] Exposition de l'API REST (`/api/chat`, `/api/documents/upload`, `/api/review`).
- [ ] Authentification JWT et gestion des sessions.
- [ ] Documentation OpenAPI interactive `/docs`.

### Phase 7 : Frontend React / TypeScript
- [ ] Chatbot interactif bilingue RTL/LTR avec citations cliquables.
- [ ] Calculateur d'héritage interactif (répartition par épouse, déduction des dettes, base 24).
- [ ] Espace de validation humaine (HITL) et visualiseur documentaire.

### Phase 8 : Évaluation globale et Benchmarking
- [ ] Mesure de la fidélité documentaire (Groundedness / Faithfulness > 95 %).
- [ ] Audit de sécurité OWASP Top 10 pour LLM (injections, fuite de données).

### Phase 9 : Dockerisation & Cloud
- [ ] Dockerfile multi-stage pour le backend et le frontend.
- [ ] `docker-compose.yml` reproductible.
- [ ] Runbooks d'exploitation et guide de déploiement cloud.
