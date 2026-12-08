# Déployer AL-MOUSTACHAR

## 1. Backend sur Render ou Railway

Connecter le dépôt GitHub et garder sa racine comme dossier du service. Utiliser Python 3.12.12. Sur Render, créer un Web Service Python, définir `PYTHON_VERSION=3.12.12` et saisir les commandes suivantes. Railway utilise `railway.json` et détecte les dépendances dans `requirements.txt`.

| Réglage | Valeur |
|---|---|
| Build Render | `pip install -r requirements.txt` |
| Démarrage | `uvicorn backend.main:app --host 0.0.0.0 --port $PORT` |
| Sonde HTTP | `/api/v1/live` |
| Instances | Une avec SQLite |
| Volume | Monter un disque Render ou un volume Railway sur `/var/data` |
| `DATABASE_URL` | `sqlite:////var/data/almoustachar.db` |

FastAPI crée les tables et applique les migrations au démarrage, après le montage du volume. Les données SQLite persistent sous le point de montage. Consulter les guides de [Render pour FastAPI](https://render.com/docs/deploy-fastapi), [Render pour les disques](https://render.com/docs/disks) et [Railway pour les volumes](https://docs.railway.com/volumes).

Dans les variables privées du backend, renseigner `APP_ENV=production`, `DATABASE_URL`, `JWT_SECRET` avec un secret aléatoire et unique d’au moins 32 caractères, `FRONTEND_URL` avec l’origine HTTPS du frontend, puis les paramètres Astra et LLM nécessaires. La liste des noms est dans `.env.example`. Ajouter les origines exactes de prévisualisation autorisées dans `CORS_ORIGINS` si elles sont utilisées. Configurer le domaine public du service Railway dans Networking.

MCP est désactivé en production tant que `MCP_ALLOWED_HOSTS` est vide. Pour une instance MCP accessible à LangFlow, définir l’hôte backend exact et contrôler l’accès réseau avant de publier les outils. `DISABLE_MCP_MOUNT=1` permet de laisser le montage désactivé.

Les comptes de démo sont désactivés en production. Après inscription d’un compte sous contrôle de l’opérateur et vérification de son identifiant, attribuer un rôle depuis le shell du service. L’utilisateur se reconnecte pour obtenir un jeton avec le nouveau rôle. Les jetons déjà émis restent valables jusqu’à expiration.

```bash
python -m backend.manage_role ID_DU_COMPTE juriste
```

## 2. Frontend sur Vercel

1. Importer le même dépôt sur Vercel. Choisir **Root Directory** `frontend` et **Framework Preset** Vite.
2. Dans **Settings → Environment Variables**, ajouter `VITE_API_URL` pour **Production**, avec l’origine HTTPS publique Render ou Railway. Fournir l’origine seule, sans chemin `/api/v1`. Cette variable est publique dans le bundle. Les clés Astra, Groq, Gemini, Agentic et JWT restent dans les variables privées du backend.
3. Définir séparément la variable pour **Preview** si nécessaire, puis autoriser l’origine de ce frontend sur le backend de test.
4. Lancer un nouveau build après toute modification de `VITE_API_URL`. Vercel utilise `npm run build`, publie `dist` et applique le rewrite SPA de `frontend/vercel.json`. Vérifier ensuite une requête du navigateur vers le backend et un rafraîchissement du frontend. [Vite sur Vercel](https://vercel.com/docs/frameworks/frontend/vite) · [Variables d’environnement Vercel](https://vercel.com/docs/environment-variables)

En local, `npm run dev` utilise un proxy vers le backend local si `VITE_API_URL` est absent. Pour un build local servi derrière un proxy qui transmet déjà `/api`, définir explicitement `VITE_API_URL=/`. Pour enregistrer une démonstration avec les comptes locaux à partir d’un build, utiliser `npm run build -- --mode demo` avec ce même proxy et un backend en mode développement.

## 3. Vérifications avant ouverture

- Appeler `/api/v1/live` pour vérifier le démarrage et `/api/v1/health` pour consulter la connectivité Astra et la présence de la configuration LLM. Tester une question fictive pour vérifier les fournisseurs eux-mêmes.
- Créer un compte de test et vérifier la connexion, la lecture des dossiers propres au compte et le blocage des actions administratives pour un citoyen.
- Le suivi de production affiche les démarches enregistrées dans la plateforme. Les dossiers judiciaires fictifs et l’espace d’échange simulé sont réservés au mode démo.
- Examiner les fichiers proposés à l’ajout Git. Le backend, le frontend et leurs fichiers de dépendances doivent être inclus dans le commit de déploiement. Garder les fichiers d’environnement réels, les bases SQLite et les captures de démonstration hors du commit.
