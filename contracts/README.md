# Contracts — schémas d'échange partagés (versionnés)

> **Statut global : PROVISOIRE.** Aucune convention de ce dossier n'est validée
> par un autre membre de l'équipe à ce stade. Ne jamais considérer un contrat
> comme actif avant validation explicite du membre concerné.

## Contenu

| Fichier | Rôle | Propriétaire du schéma |
|---|---|---|
| `graph_invocation.schema.json` | Contrat d'invocation **FastAPI ↔ LangGraph** : entrée, sortie, statuts globaux, erreurs structurées, sources juridiques, version | Youssef (orchestration) |

## Règles de versioning (règle commune de l'équipe)

1. La version est portée par le champ `version` du schéma (`0.1.0-provisional` actuellement).
2. Toute modification **cassante** = nouvelle version majeure + annonce à l'équipe **avant** le commit.
3. Jamais de modification silencieuse d'un schéma partagé.
4. Avant intégration : partager le contrat, un exemple d'entrée/sortie et les cas d'erreur attendus.

## Points à confirmer par membre

| Membre | Points ouverts sur ce contrat |
|---|---|
| **Ayman** | Transport de l'invocation (REST synchrone ? polling d'un `run_id` ?), authentification interne, timeouts, mapping des erreurs FastAPI ↔ graphe, persistance de l'état en PostgreSQL |
| **Younes** | Forme exacte de `agent_result` du Legal Agent, correspondance `sources[]` ↔ sortie du service RAG, comportement d'abstention (statut + message) |
| **Amal** | Forme exacte de `agent_result` du Document Agent, sémantique de `document_id`, nomenclature des statuts agent (`queued/processing/completed/needs_review/failed`) |
| **Samia** | Mapping des statuts globaux vers l'affichage UI, champs de `sources[]` réellement affichés à l'utilisateur |

## Questions ouvertes (voir `x-team-validation` dans le JSON)

- L'invocation du graphe est-elle synchrone ou asynchrone avec suivi de run ?
- Qui possède et valide les règles métier du calculateur d'héritage ?
- Les noms de champs de `SourceReference` devront être alignés avec le **Data
  Schema v1.0** du corpus (l'échantillon actuel n'a que `reference`/`contenu`,
  sans identité de document ni métadonnées).
