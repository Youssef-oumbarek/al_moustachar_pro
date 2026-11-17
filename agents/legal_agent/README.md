# agents/legal_agent — PLACEHOLDER (propriété de Younes)

> **⚠️ Ne pas implémenter ce module ici.** Le Legal Agent est développé par
> **Younes** (Langflow Legal Agent Engineer) dans la plateforme Agentic AI.
> Ce dossier ne sert qu'à matérialiser l'emplacement d'intégration et le
> contrat attendu par l'orchestration.

## Mission (rappel de la fiche individuelle)

Agent de consultation juridique bilingue : reçoit une question, interroge le
service RAG fourni par Ayman, retourne une réponse structurée avec les articles
et extraits **réellement retrouvés**. Signale l'absence de preuve plutôt que de
fabriquer une référence.

## Contrat provisoire consommé par LangGraph (à valider avec Younes)

**Entrée :** `question`, `language`, `session_id`, `context`
**Sortie :** `agent`, `status`, `answer`, `sources[]`, `confidence`,
`requires_human_review`, `error`

Aucun livrable de ce module n'existe à ce stade (ni flow exporté, ni prompt,
ni Agent Card). L'orchestration utilisera un **mock contractuel** documenté
jusqu'à ce que Younes livre `agents/legal_agent/flow.json`.
