# AL-MOUSTACHAR — ENVIRONMENT VARIABLES REFERENCE

**Projet :** AL-MOUSTACHAR — Assistant Juridique Intelligent Marocain  
**Sécurité :** Ne JAMAIS committer de valeurs réelles dans ce fichier  

---

## 1. Référentiel complet des variables d'environnement

| Variable | Description | Environnements | Exemple / Format |
|---|---|---|---|
| `OPENROUTER_API_KEY` | Clé API unifiée pour les LLMs | Tous | `sk-or-v1-****************` |
| `OPENROUTER_MODEL` | Modèle de raisonnement juridique principal | Tous | `anthropic/claude-3.5-sonnet` |
| `OPENROUTER_FAST_MODEL` | Modèle économique et rapide (Perception/Vision) | Tous | `google/gemini-2.5-flash` |
| `OPENROUTER_EMBEDDING_MODEL` | Ancien modèle client-side (legacy, non utilisé par le RAG) | — | `text-embedding-3-large` |
| `ASTRA_DB_ID` | UUID identifiant la base Astra DB | Tous | `456fe298-e86e-4244-bb25-495b672793f4` |
| `ASTRA_DB_API_ENDPOINT` | Endpoint HTTPS de la Data API Astra | Tous | `https://<id>-us-east-2.apps.astra.datastax.com` |
| `ASTRA_DB_APPLICATION_TOKEN` | Token d'accès sécurisé Astra DB | Tous | `AstraCS:<client_id>:<token>` |
| `ASTRA_DB_CLIENT_ID` | Client ID Astra DB | Production | Chaîne alphanumérique |
| `ASTRA_DB_CLIENT_SECRET` | Client Secret Astra DB | Production | Chaîne secrète |
| `ASTRA_DB_KEYSPACE` | Keyspace par défaut dans Astra DB | Tous | `default_keyspace` |
| `ASTRA_VECTORIZE_PROVIDER` | Fournisseur d'embeddings intégré à Astra DB | Tous | `nvidia` |
| `ASTRA_VECTORIZE_MODEL` | Modèle d'embeddings Vectorize | Tous | `NV-Embed-QA` |
| `ASTRA_LEGAL_COLLECTION` | Collection Vectorize des articles de loi | Tous | `legal_articles_vectorize` |
| `ASTRA_FAQ_COLLECTION` | Collection Vectorize des FAQ administratives | Tous | `faq_entries_vectorize` |
| `LANGFLOW_SERVER_URL` | URL de l'instance d'exécution Langflow | Tous | `http://localhost:7860` |
| `LANGFLOW_API_TOKEN` | Jeton JWT d'accès programmatique Langflow | Tous | `eyJhbGciOiJIUzI1Ni...` |
| `JWT_SECRET_KEY` | Clé de signature des sessions et auth interne | Backend | Chaîne hexadécimale 256 bits |
| `JWT_ALGORITHM` | Algorithme de hachage JWT | Backend | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Durée de validité des jetons de session | Backend | `1440` (24 heures) |
| `CORS_ORIGINS` | Origines autorisées pour les requêtes frontend | Backend | `http://localhost:3000,http://localhost:5173` |

---

## 2. Procédure d'installation locale

1. Copier [.env.example](file:///c:/Users/youss/OneDrive/Bureau/Projet_fin_formation/.env.example) vers `.env`.
2. Renseigner les clés secrètes fournies en dehors de Git.
3. Vérifier que Git ignore bien `.env` via `git status`.
