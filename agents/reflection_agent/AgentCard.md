# AGENT CARD — REFLECTION AGENT (AL-MOUSTACHAR)

**Nom de l'agent :** `reflection_agent`  
**Version :** 1.0.0  
**Responsable technique :** Youssef Oumbarek (Tech Lead) & Antigravity  
**Plateforme d'exécution :** Langflow v1.7.0 (Workflow JSON exportable)  

---

## 1. Mission et Responsabilités
- Contrôler systématiquement la fidélité documentaire (Groundedness / Faithfulness) de la réponse proposée par les agents métier avant son exposition à l'utilisateur.
- Valider l'authenticité des citations d'articles par rapport aux extraits effectivement renvoyés par la recherche Astra DB.
- Détecter les formulations incertaines ou affirmatives non justifiées.
- Produire un verdict :
  - `VALIDATED` : Réponse conforme et sourcée, transmise au client.
  - `RETRY` : Éléments manquants ou requête imprécise, déclenche une nouvelle recherche avec requête reformulée (dans la limite de 3 itérations).
  - `ABSTAIN` : Sources insuffisantes après vérification, déclenche l'abstention formelle sans hallucination.

---

## 2. Invariants d'Orchestration (Sécurité anti-boucle)
- **Nombre maximal de cycles** : `MAX_ITERATIONS = 3`.
- **Borne dure schéma** : `HARD_ITERATION_CAP = 5`.
- **Politique de dégradation gracieuse** : Si au bout de 3 cycles la réponse n'atteint pas le score de fidélité $\ge 0.90$, l'orchestrateur force l'abstention explicite.
