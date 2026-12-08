# AGENT CARD — DOCUMENT AGENT (AL-MOUSTACHAR)

**Nom de l'agent :** `document_agent`  
**Version :** 1.0.0  
**Responsable technique :** Amal (Document Intelligence & OCR Engineer) & Antigravity  
**Plateforme d'exécution :** Langflow v1.7.0 (Workflow JSON exportable)  

---

## 1. Mission et Responsabilités
- Traiter les documents déposés par les utilisateurs (PDF natifs, scans de contrats, jugements, actes sous seing privé).
- Extraire fidèlement le texte par OCR multimodal sans exécuter d'instruction malveillante dissimulée dans le document.
- Structurer l'acte juridique : identification des parties, clauses substantielles, engagements financiers et points de vigilance.
- Mesurer un score de qualité OCR et basculer en Human Review si la lisibilité est douteuse (< 80 %).

---

## 2. Contrat d'Interface JSON

### Entrées
- `document_id` (str) : Identifiant unique du document uploadé.
- `file_bytes` / `file_path` : Emplacement temporaire sécurisé du fichier.
- `task` (str) : `"extract_and_analyze"` | `"ocr_only"` | `"risk_detection"`.

### Sorties
- `agent` : `"document_agent"`
- `status` : `"completed"` | `"needs_review"` | `"failed"`
- `extracted_text` : Transcription textuelle complète.
- `document_type` : Catégorie juridique détectée.
- `key_clauses` : Tableau de clauses majeures repérées.
- `ocr_quality` : Score de lisibilité [0.0 - 1.0].
- `requires_human_review` : Vrai si des zones critiques sont illisibles.
