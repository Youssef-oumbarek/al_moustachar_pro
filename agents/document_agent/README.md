# agents/document_agent — PLACEHOLDER (propriété d'Amal)

> **⚠️ Ne pas implémenter ce module ici.** Le Document Agent (OCR, Vision,
> extraction, analyse structurée) est développé par **Amal** (Document
> Intelligence / OCR Engineer). Ce dossier ne sert qu'à matérialiser
> l'emplacement d'intégration et le contrat attendu par l'orchestration.

## Mission (rappel de la fiche individuelle)

OCR et extraction de texte depuis PDF/images, analyse structurée, synthèse et
signalement des passages illisibles ou incertains.

## Contrat provisoire consommé par LangGraph (à valider avec Amal)

**Entrée :** `document_id`, `task`, `language`, `session_id`
**Sortie :** `agent`, `status`, `extracted_text`, `analysis`, `confidence`,
`requires_human_review`, `error`

Statuts agent attendus (provisoires) : `queued / processing / completed /
needs_review / failed`.

Aucun livrable de ce module n'existe à ce stade (ni module OCR, ni schéma de
sortie, ni Agent Card). L'orchestration utilisera un **mock contractuel**
documenté jusqu'à ce qu'Amal livre son module.
