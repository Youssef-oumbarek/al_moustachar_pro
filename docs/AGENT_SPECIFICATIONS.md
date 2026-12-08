# AL-MOUSTACHAR — AGENT SPECIFICATIONS

**Projet :** AL-MOUSTACHAR — Assistant Juridique Intelligent Marocain  
**Version :** 1.0  

---

## 1. Legal Agent (Agent de Consultation Juridique Bilingue)

- **Responsable** : Younes (Langflow Legal Agent Engineer)
- **Objectif** : Traiter les interrogations juridiques relatives au droit marocain (civil, commercial, famille, pénal, travail, administratif).
- **Entrées** : `question` (str), `language` ("ar"|"fr"), `session_id` (str), `context` (dict).
- **Sorties** : `status` ("completed"|"failed"), `answer` (str), `sources` (list[SourceReference]), `confidence` (float), `requires_human_review` (bool).
- **Modèle LLM recommandé** : `anthropic/claude-3.5-sonnet` (OpenRouter).
- **Prompt Système Clé** :
  > "Tu es AL-MOUSTACHAR, assistant juridique spécialisé en droit marocain. Réponds uniquement à partir des textes de lois officiels fournis dans le contexte RAG. Cite formellement chaque article utilisé (ex: المادة 78 من مدونة الأسرة). Si le contexte ne contient pas les éléments suffisants pour répondre de manière certaine, déclare expressément ton indisponibilité d'information sans rien inventer."
- **Politique d'abstention** : Déclenchée si aucune source n'atteint le seuil de similarité minimal de 0.65 dans Astra DB.

---

## 2. Document Agent (Agent d'Analyse Documentaire et OCR)

- **Responsable** : Amal (Document Intelligence & OCR Engineer)
- **Objectif** : Extraire et analyser des actes juridiques scannés ou numériques (contrats, procurations, jugements, attestations).
- **Entrées** : `document_id` (UUID), `file_bytes` / `file_path`, `task` ("summary"|"extract_clauses"|"detect_risks"), `language` ("ar"|"fr").
- **Sorties** : `extracted_text` (str), `document_type` (str), `clauses` (list[dict]), `unclear_passages` (list[str]), `ocr_quality_score` (float), `requires_human_review` (bool).
- **Modèle LLM / Vision recommandé** : `google/gemini-2.5-flash` (multimodal native).
- **Sécurité des données** : Le contenu des documents utilisateurs est traité comme une donnée non fiable (Untrusted Data) et n'est jamais exécuté comme instruction système.

---

## 3. Inheritance Agent (Calculateur Successoral Malékite)

- **Responsable** : Youssef Oumbarek & Équipe
- **Objectif** : Assister l'utilisateur dans l'évaluation des successions conformément aux règles de la Moudawana (Livre VI).
- **Entrées** : `deceased_gender` ("M"|"F"), `total_assets` (float), `total_debts` (float), `wives_info` (list[dict]), `ascendants` (dict), `descendants` (dict), `siblings` (dict).
- **Sorties** : `net_estate` (float), `problem_base` (int: ex. 24, 12, 6), `case_type` ("équitable"|"awl"|"radd"), `shares_breakdown` (list[dict]), `legal_explanations` (str), `disclaimer` (str).
- **Règle fondamentale** : Les calculs suivent strictement les quote-parts coraniques (Fard : 1/2, 1/4, 1/8, 2/3, 1/3, 1/6) et l'agnation (Ta'sib). Pour toute situation complexe (cas omariens, exclusion ambiguë), le statut `requires_human_review: true` est activé avec recommandation de consulter un adoul.

---

## 4. Reflection Agent (Agent de Contrôle Qualité & Évaluation)

- **Responsable** : Youssef Oumbarek (Tech Lead)
- **Objectif** : Auto-évaluation critique de la réponse proposée avant délivrance à l'utilisateur.
- **Vérifications automatiques** :
  1. *Faithfulness* : Chaque affirmation de la réponse est-elle appuyée par les articles extraits d'Astra DB ?
  2. *Citation Check* : Les articles cités (ex: Art. 78) existent-ils réellement dans le contexte fourni ?
  3. *Language Consistency* : La langue de la réponse correspond-elle à la langue détectée de la question ?
- **Verdict** : `VALIDATED` (diffusion), `RETRY` (reformulation de requête RAG), ou `ABSTAIN` (abstention explicite).

---

## 5. Fallback Agent (Agent d'Orientation et Sécurité)

- **Responsable** : Ayman & Youssef
- **Objectif** : Traiter les demandes en dehors du périmètre juridique marocain ou les questions incompréhensibles.
- **Réponse standard** : Message de service clair demandant une reformulation et rappelant les 3 domaines couverts (consultation juridique, analyse documentaire, calcul d'héritage) avec avertissement légal systématique.
