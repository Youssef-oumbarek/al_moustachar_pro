# AGENT CARD — LEGAL AGENT (AL-MOUSTACHAR)

**Nom de l'agent :** `legal_agent`  
**Version :** 1.0.0  
**Responsable technique :** Younes (Langflow Legal Agent Engineer) & Antigravity  
**Plateforme d'exécution :** Langflow v1.7.0 (Workflow JSON exportable)  

---

## 1. Mission et Responsabilités
- Répondre aux questions juridiques posées en arabe ou en français portant sur le corpus juridique marocain.
- Interroger la collection vectorielle Astra DB `legal_articles` pour récupérer les articles de lois officiels pertinents.
- Structurer la réponse avec des références exactes et formelles (nom du dahir/loi, numéro d'article, extrait textuel).
- Déclencher l'abstention formelle dès lors que les sources récupérées sont insuffisantes ou non concluantes.

---

## 2. Contrat d'Interface JSON

### Entrées
- `question` (str) : Requête en langage naturel de l'utilisateur.
- `session_id` (str) : Identifiant unique de session (UUID v4).
- `language` (str) : `ar` ou `fr`.

### Sorties
- `agent` : `"legal_agent"`
- `status` : `"completed"` | `"failed"`
- `answer` : Texte de la réponse argumentée ou message d'abstention.
- `sources` : Liste d'objets `SourceReference` (document_id, article_reference, content_excerpt, language).
- `confidence` : Score de confiance entre 0.0 et 1.0.
- `requires_human_review` : Booléen signalant si le cas nécessite l'arbitrage d'un juriste.

---

## 3. Garde-fous et Sécurité (Anti-Hallucination)
- **Règle négative stricte** : Aucune invention de dahir, décret ou numéro d'article.
- **Seuil de similarité cosinus** : $\ge 0.65$ sur les scores Astra Vectorize (`$vectorize`, embedding calculé côté Astra DB).
- **Avertissement légal obligatoire** : Rappel systématique que l'orientation fournie ne se substitue pas à un professionnel assermenté.
