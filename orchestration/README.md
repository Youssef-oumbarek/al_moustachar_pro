# Orchestration — AL-MOUSTACHAR (couche LangGraph)

**Propriétaire :** Youssef Oumbarek — Technical Lead & LangGraph Engineer
**Encadrante :** Mme Nihal Bouziane

## Mission

Construire le **Main Workflow LangGraph** : recevoir la demande depuis l'API,
déterminer le parcours, appeler l'agent adapté, contrôler son résultat, lancer
une correction bornée ou demander une validation humaine, puis retourner une
réponse structurée et traçable.

## Avancement (plan J1 → J5 de la fiche individuelle)

- [x] **J1** — État partagé (`state.py`) + contrat d'invocation (`contracts/`) — *Tâche 0*
- [x] **J2** — Graphe minimal exécutable `START → analyze → route → mock_agent → validate → END` — *Tâche 1*
- [x] **J3** — Supervisor + routes conditionnelles `legal` / `document` / `inheritance` / `fallback` + tests — *Tâche 2*
- [ ] **J4** — Adaptateurs d'appel agents (contrats validés avec Younes et Amal)
- [ ] **J5** — Contrôle des sources, gestion d'erreurs, boucle bornée, interruption HITL testée

## Fichiers

| Fichier | Rôle | Statut |
|---|---|---|
| `state.py` | Schéma Pydantic v2 de l'état partagé du graphe (source unique de vérité) | ✅ Tâche 0 |
| `__init__.py` | Exports publics du package | ✅ Tâche 0 |
| `graph.py` | StateGraph J3 : Supervisor déterministe (`select_node_for_intent`), edges conditionnelles vers 4 branches (`legal_agent` / `document_agent` / `inheritance_calculator` / `fallback`), convergence sur `validate`, abstention sans sources | ✅ Tâche 2 |
| `nodes/` | Nœuds analyze / route / validate / finalize / hitl | ⏳ J5 (non créé — nœuds encore dans `graph.py`) |
| `adapters/` | Adaptateurs d'appel agents (mocks contractuels d'abord) | ⏳ J4 (non créé) |

## Choix de conception de `state.py`

1. **Pydantic v2 plutôt que TypedDict brut** : validation stricte aux frontières
   des nœuds (F-07, F-10), champs obligatoires contrôlés, bornes explicites.
2. **`use_enum_values=True`** : les valeurs sont sérialisées en chaînes, ce qui
   garde l'état directement transmissible via JSON (FastAPI ↔ PostgreSQL).
3. **`extra="forbid"`** : toute clé inconnue est rejetée (validation d'entrée
   stricte, protection contre les états mal formés).
4. **Séparation stricte des nomenclatures de statut** :
   - `WorkflowStatus` = statuts **globaux UI** (`processing / completed /
     needs_review / rejected / failed`) — contrat avec Samia ;
   - `AgentStatus` = statuts **par agent** (`queued / processing / completed /
     needs_review / failed / timeout`) — contrat provisoire avec Amal ;
   - les deux ne sont jamais mélangés dans un même champ.
5. **`agent_result` reste un dict opaque** tant que les contrats JSON des
   agents (Younes / Amal) ne sont pas figés. Pas de structure inventée.
6. **Boucle bornée** : `MAX_ITERATIONS = 3` (cible runtime, provisoire) et
   `HARD_ITERATION_CAP = 5` (borne dure au niveau du schéma). `iteration_count`
   ne peut jamais dépasser le cap → pas de boucle infinie possible au niveau
   de l'état.
7. **`hitl_decision` par défaut `not_required`** : la majorité des requêtes ne
   nécessitent pas de revue ; `pending` n'apparaît qu'après une interruption.
8. **`sources: list[SourceReference]`** : une liste vide signifie *« aucune
   preuve »* et doit conduire à l'abstention (F-03/F-04, jamais de citation
   fabriquée).

## Décisions encore provisoires (à valider par l'équipe)

| Décision | Statut | À valider avec |
|---|---|---|
| `MAX_ITERATIONS = 3` | Provisoire | Encadrante + équipe |
| Seuils de `confidence` (aucun seuil codé pour l'instant) | Provisoire | Équipe, après baseline mesurée |
| Champs de `SourceReference` vs Data Schema v1.0 du corpus | Provisoire | Ayman / Younes |
| Nommage des intents (`legal_question`, ...) | Provisoire | Équipe |
| Nomenclature `AgentStatus` (timeout ajouté par l'orchestration) | Provisoire | Amal / Younes |
| Mapping statuts agent → statuts globaux | À définir | Samia |
| **IDs de nœuds = valeurs `SelectedAgent`** (mapping 1:1 état ↔ topologie) | Décision J3 à confirmer | Équipe |
| **Détection d'intention** : défaut `legal_question` pour toute question contenant des lettres ; `unknown` uniquement si aucun caractère alphabétique (chiffres/symboles purs) → fallback | Provisoire J3 | Équipe (le vrai Supervisor J5 pourra affiner) |
| **Message fallback exposé tel quel** par `validate` (message de service, pas d'info juridique — contourne la règle d'abstention) | Provisoire J3 | Samia / encadrante |
| **Branche document sans sources** : abstention dédiée « analyse de documents non disponible » (≠ abstention juridique) | Provisoire J3 | Samia / Amal |
| **Placeholder inheritance** : échec contrôlé systématique `INHERITANCE_RULES_NOT_VALIDATED` tant que les règles ne sont pas validées par un expert et que les données (héritiers/actif) n'existent pas dans l'état | Provisoire J3 | Propriétaire des règles métier à désigner |

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest tests/orchestration/test_state.py -v
```

## Règles du module

- Ne pas modifier `agents/`, le backend FastAPI ou le frontend (ownership des
  autres membres) — seulement définir les interfaces ici.
- Ne jamais inventer une source ou une réponse juridique.
- Ne jamais committer `.env` ou des clés d'API.
