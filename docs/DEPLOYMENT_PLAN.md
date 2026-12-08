# AL-MOUSTACHAR — DEPLOYMENT PLAN

**Projet :** AL-MOUSTACHAR — Assistant Juridique Intelligent Marocain  
**Cibles :** Local (Windows) • Docker Compose • Cloud Kubernetes / Container Apps  

---

## 1. Environnements cibles

### 1.1 Environnement Local (Développement)
- **OS** : Windows 11 / Linux
- **Python** : 3.12+ (environnement virtuel `.venv`)
- **Node.js** : 20+ pour le frontend React
- **Services distants gérés** : DataStax Astra DB (Cloud us-east-2), OpenRouter API

### 1.2 Environnement Docker (Conteneurisation reproductible)
- Fichier d'orchestration : `docker-compose.yml`
- Conteneurs :
  - `almoustachar-backend` : FastAPI + LangGraph runtime (port 8000)
  - `almoustachar-frontend` : Nginx servant le build React TypeScript (port 3000)
  - `almoustachar-langflow` : Instance Langflow locale (port 7860)

```yaml
version: '3.8'

services:
  backend:
    build:
      context: .
      dockerfile: docker/Dockerfile.backend
    ports:
      - "8000:8000"
    env_file:
      - .env
    depends_on:
      - langflow

  langflow:
    image: langflowai/langflow:latest
    ports:
      - "7860:7860"
    environment:
      - LANGFLOW_AUTO_SAVING=true
    volumes:
      - langflow_data:/root/.langflow

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    ports:
      - "3000:80"
    depends_on:
      - backend

volumes:
  langflow_data:
```

---

## 2. Déploiement Cloud (Production)

- **Hébergement Frontend** : Vercel / Netlify ou AWS S3 + CloudFront.
- **Hébergement Backend** : Google Cloud Run ou Azure Container Apps (serverless, scalabilité à zéro pour maîtriser les coûts).
- **Base de données** : DataStax Astra DB (Serverless, réplication multirégionale).
- **Monitoring** : Alertes de quota sur OpenRouter et Astra DB.
