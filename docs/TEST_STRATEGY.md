# AL-MOUSTACHAR — TEST STRATEGY

**Projet :** AL-MOUSTACHAR — Assistant Juridique Intelligent Marocain  
**Framework de test :** Pytest 8.0+  

---

## 1. Pyramide de tests

```text
               / \
              /   \       Tests End-to-End & RAG Triad (15%)
             / E2E \      • Scénarios complets Chat / Ingestion / Review
            /───────\
           /         \     Tests d'Intégration & Adaptateurs (35%)
          /  Integ    \    • AstraDBAdapter, LangflowClient, FastAPI endpoints
         /─────────────\
        /               \   Tests Unitaires Déterministes (50%)
       /    Unitaires    \  • State, Graph, Supervisor, Parsing, Pydantic v2
      /───────────────────\
```

---

## 2. Inventaire et Couverture des Tests

1. **Tests unitaires d'orchestration (80 tests initiaux préservés)** :
   - `test_state.py` : Validation stricte des types Pydantic v2, invariants de boucles, détection de langues (`ar`, `fr`), rejets de questions vides.
   - `test_graph.py` : Routage déterministe du superviseur, transitions conditionnelles, gestion d'erreurs non fatales, politique d'abstention explicite sans sources.
2. **Tests d'intégration des adaptateurs (5 nouveaux tests passants)** :
   - `test_adapters.py` : Validation des paramètres d'initialisation Astra DB, gestion des erreurs d'authentification, parsing des sorties Langflow.
3. **Tests d'évaluation RAG & Non-régression** :
   - Vérification sur un jeu de 50 questions juridiques représentatives : 100 % des sources citées doivent être réelles et présentes dans la base Astra DB.

---

## 3. Commandes d'exécution

```powershell
# Exécution de l'ensemble de la suite de tests (85 tests)
.\.venv\Scripts\pytest -v

# Exécution avec rapport de couverture
.\.venv\Scripts\pytest --cov=orchestration --cov-report=term-missing
```
