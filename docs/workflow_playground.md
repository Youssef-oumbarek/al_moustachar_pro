# Tester les workflows AL-MOUSTACHAR

Les données d’essai se trouvent dans [workflow_playground_payloads.json](workflow_playground_payloads.json). Chaque cas donne le corps `backend`, le corps `langflow`, ou les deux. Pour le Playground graphique, coller uniquement la valeur de `langflow.input_value` dans Chat Input. Pour l’API LangFlow, envoyer l’objet `langflow` complet. Démarrer une session neuve par cas pour éviter que l’historique influence le résultat.

Utiliser une instance et des comptes de démonstration. Les essais lisent le corpus sans réindexation. La route `/chat` peut cependant écrire la conversation dans `chat_messages` et LangFlow peut historiser ses exécutions. Pour un essai sans aucune écriture Astra, utiliser les tests simulés ci-dessous ou une instance isolée telle que le banc de [démo locale](demo_video_al_moustachar/local_demo.py), qui garde l’historique de chat en mémoire.

## Workflows LangFlow et routes backend

Les exports sont dans `agents/<agent>/flow.json`. Les noms ci-dessous sont les valeurs par défaut de l’adaptateur pour `POST /api/v1/run/{workflow}`. Les exports portent des noms sans suffixe `-1`. Pour un flow publié ou importé, utiliser le nom ou l’UUID indiqué par son panneau API. Les variables `AGENTIC_*_URL` peuvent remplacer ces valeurs.

| Agent | Nom côté adaptateur | Entrée et résultat attendus |
|---|---|---|
| Juridique | `almoustachar_legal_agent-1` | Question FR/AR. Texte du Chat Output avec références traçables ou abstention explicite. L’export utilise `moroccan_legal_search` via MCP. |
| Réflexion | `almoustachar_reflection_agent-1` | Question, réponse candidate et références, sous forme de JSON sérialisé dans `input_value`. Verdict de validation, révision ou escalade. L’export MCP donne un verdict textuel. Le générateur contient aussi une variante qui renvoie `audit_status`, `confidence_score`, `certified_for_delivery` et `requires_jurist_intervention`. Vérifier la variante effectivement publiée. |
| Orientation | `almoustachar_fallback_agent-1` | Question hors sujet. Message d’orientation sans règle juridique inventée. |
| Héritage | `almoustachar_inheritance_agent` | Situation fictive, sous forme de JSON sérialisé dans `input_value`. Vérifier la validité, le total net, les parts et les références. |
| Documentaire | `almoustachar_document_agent-1` | Texte d’un contrat fictif. Rapport d’audit, références et limites. |

L’adaptateur normalise le texte des enveloppes telles que `outputs`, `results`, `message` et `text`. Un HTTP 200 ne suffit pas. Ouvrir le Chat Output et contrôler que le message est exploitable et que les appels aux outils ont réellement abouti. Pour une requête API, configurer l’authentification dans les variables privées du client HTTP. L’adaptateur envoie `Authorization` et `x-api-key` lorsque le jeton est configuré.

| Route backend sous `/api/v1` | Contrat et contrôles |
|---|---|
| `GET /health`, `GET /mcp/tools` | Santé et inventaire MCP. Une liste d’outils ne prouve pas que le Playground peut les appeler. Dans LangFlow, vérifier l’initialisation et la liste d’actions du serveur MCP à l’adresse `/mcp/`. |
| `POST /chat` | `question`, `language`, `use_rag`, `session_id` facultatif. Lire `intent`, `selected_agent`, `status`, `final_answer`, `sources`, `confidence` et `requires_human_review`. Pour une question juridique, cette route utilise le RAG Astra et la réflexion locale via la chaîne LLM. |
| `POST /documents/analyze-text` et `POST /documents/upload` | Texte JSON ou fichier multipart. Vérifier `analysis`, `sources`, `status`, `confidence`, `requires_human_review` et `error`. Pour le bail fictif, contrôler la référence à l’article 33 de la loi 49-16 si l’analyse aboutit. |
| `POST /inheritance/calculate` | JSON de la situation. `is_valid`, `net_estate`, `heir_shares` et `legal_references`. La route peut revenir au calculateur local si le résultat externe est inutilisable. |
| `GET /reviews/pending` | Accessible à un juriste ou à un administrateur authentifié. Contrôler le refus en anonyme ou citoyen. Peut renvoyer les entrées de démo. Le drapeau de revue dans `/chat` ne prouve pas qu’un nouveau dossier existe dans cette liste. |
| `POST /reviews/{review_id}/decide` | Écrit une décision et une trace d’audit. Pour une validation d’interface, utiliser uniquement un dossier jetable sur une instance de test. Entrées `decision`, `jurist_comment`, `modified_answer` facultatif. |

Le parcours juridique de `/chat` utilise d’abord une recherche vectorielle filtrée par `law_name`, enrichie par des correspondances exactes d’articles. Le workflow LangFlow s’appuie sur un outil MCP qui effectue une recherche vectorielle avec un filtre de domaine lorsqu’il est fourni. Les deux chemins peuvent donc classer les articles différemment.

## Résultats à contrôler

| Cas de la fixture | Critères |
|---|---|
| `chikak_fr`, `chikak_ar` | Réponse dans la langue de la question. Vérifier les références à la Moudawana, articles 94–97, et que les passages soutiennent le texte. |
| `consentement_fr`, `consentement_ar` | Vérifier l’article 114. Contrôler que la réponse distingue le consentement mutuel du khul. |
| `khul_fr`, `khul_ar` | Vérifier les articles 115–120 et leur provenance. Pour LangFlow, relever explicitement les articles manquants dans la trace MCP. |
| `hors_perimetre`, `abstention_ar` | Aucune règle inventée. Si le RAG s’abstient explicitement dans le backend, attendre HTTP 200, `status: degraded`, `confidence <= 0.35`, `requires_human_review: true`. Un HTTP 503 est une indisponibilité fournisseur. |
| `reflection_sans_sources` | Dans LangFlow, attendre le refus de valider et une escalade. Pour l’appel MCP isolé, attendre `REJECTED_NO_SOURCES`, confiance `0` et revue requise. |
| `fallback_orientation` | Tester directement le flow d’orientation. Le routeur backend actuel peut envoyer une phrase non juridique au RAG, car son repli vers `legal_question` couvre de nombreuses questions textuelles. |

Le score de similarité backend ne constitue pas une vérification juridique. Une réponse partielle peut porter `needs_review` avec un score supérieur à 0,35. Le plafond s’applique à l’abstention détectée. L’outil MCP `verify_legal_citations` vérifie actuellement la présence et la forme des citations. Il ne vérifie pas leur existence dans Astra. Le générateur LangFlow dispose aussi d’une variante Reflection qui approuve par défaut si le JSON est illisible. Une approbation de ce type doit faire échouer le scénario.

## Test rapide dans PowerShell

Depuis la racine, sur le backend de démonstration, lire la fixture en UTF-8 et n’afficher que les champs nécessaires. Adapter le port à l’instance de test.

```powershell
$cases = Get-Content -LiteralPath 'docs/workflow_playground_payloads.json' -Raw -Encoding UTF8 | ConvertFrom-Json
$body = [System.Text.Encoding]::UTF8.GetBytes(($cases.chikak_ar.backend | ConvertTo-Json -Depth 6 -Compress))
Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:8000/api/v1/chat' -ContentType 'application/json; charset=utf-8' -Body $body -TimeoutSec 110 |
    Select-Object language,intent,selected_agent,status,sources,confidence,requires_human_review
```

Le dépôt fournit déjà `scripts/test_workflows.py` pour appeler plusieurs nœuds directement, dont le RAG et l’audit avec les fournisseurs réels. Certains libellés de ce script mentionnent encore OpenRouter. Pour les assertions reproductibles, exécuter les suites existantes avec fournisseurs simulés.

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_legal_abstention.py tests/test_legal_retrieval.py tests/test_agentic_workflows.py -q
```

Ces tests couvrent notamment une réponse FR/AR qui s’abstient malgré une confiance initiale de 0,82, la recherche sans article et la normalisation des réponses LangFlow.

## Diagnostic en cas d’échec

- Le Playground doit montrer un Chat Output exploitable. Dans le flow juridique, vérifier dans la trace si l’outil MCP a été appelé, avec quel domaine, et quels articles il a retournés. `Error loading actions` indique un échec dès la connexion ou la découverte des outils. Contrôler l’URL MCP, le transport configuré et la visibilité du serveur depuis LangFlow.
- Dans FastAPI, relever l’étape et le code uniquement. Dans cette application, un 503 sur `/chat` s’accompagne d’un log `Legal chat RAG failed`. Distinguer une erreur `AstraVectorizeError` d’une panne `LLMProviderError`. L’adaptateur LLM journalise le fournisseur et le motif en cas de timeout ou de réponse HTTP en échec.
- Pour une revue requise malgré des sources présentes, contrôler les avertissements de réflexion, notamment un JSON non valide ou un fournisseur indisponible. Comparer ensuite les références retournées avec le texte de la réponse.
- Ne partager dans un ticket ni en-têtes d’authentification, ni copie du fichier d’environnement, ni corps bruts de réponses d’erreur. Conserver le nom du cas, le code HTTP, le fournisseur, le statut métier, les numéros d’articles et le drapeau de revue.
