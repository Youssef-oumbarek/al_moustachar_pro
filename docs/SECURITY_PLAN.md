# AL-MOUSTACHAR — SECURITY & GOVERNANCE PLAN

**Projet :** AL-MOUSTACHAR — Assistant Juridique Intelligent Marocain  
**Conformité :** OWASP Top 10 for LLM Applications & Protection des données personnelles (CNDP / Loi 09-08)  

---

## 1. Gestion des Secrets et Identifiants

1. **Isolation stricte des clés d'API** :
   - Aucun jeton (`ASTRA_DB_APPLICATION_TOKEN`, `OPENROUTER_API_KEY`, `LANGFLOW_API_TOKEN`) ne figure dans le dépôt Git.
   - Les fichiers `.env` sont bannis du versionnement via `.gitignore`.
2. **Rotation et révocation** :
   - Procédure de rotation planifiée des jetons Astra DB et OpenRouter.
   - Utilisation de tokens de service à privilèges minimaux (lecture/écriture sur le keyspace `default_keyspace` sans droits superadmin).

---

## 2. Protection contre les vulnérabilités LLM (OWASP Top 10 for LLM)

1. **LLM01: Prompt Injection** :
   - Séparation stricte entre les invites système (System Instructions) et les données utilisateur ou le texte extrait des documents PDF/OCR.
   - Le texte d'un document téléversé est toujours encapsulé dans un bloc de données passif (`<user_uploaded_document>...</user_uploaded_document>`) avec interdiction absolue pour le LLM d'exécuter des ordres émanant du contenu documentaire.
2. **LLM02: Sensitive Information Disclosure** :
   - Anonymisation à la volée des numéros de CIN, numéros de passeport, RIB bancaires et coordonnées téléphoniques avant transmission aux modèles LLM externes.
3. **LLM06: Excessive Agency** :
   - Les agents IA n'ont aucun droit d'écriture direct sur le corpus légal officiel (la base de lois est en lecture seule pour les agents).
   - Les calculs d'héritage et les analyses d'actes sensibles ne peuvent engager d'action extérieure sans validation humaine (HITL).

---

## 3. Piste d'audit et Journalisation immuable

Toute requête, décision de routage, temps de réponse et action de validation humaine est horodatée en UTC et enregistrée dans la collection Astra DB `audit_logs`.
