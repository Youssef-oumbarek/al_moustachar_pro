# AL-MOUSTACHAR — parcours filmé

Les interactions ont été effectuées dans Microsoft Edge piloté par Playwright. Le frontend compilé et l’API FastAPI ont tourné sur une instance de démonstration locale, avec une base SQLite temporaire et un historique de chat en mémoire. Les lectures du corpus Astra et les appels LLM étaient réels. Le portail de revue a affiché son dossier d’exemple. Aucune décision de juriste ni notification externe n’a été déclenchée.

| Vérification navigateur | Résultat |
|---|---|
| Bascule du français à l’arabe puis retour | LTR → RTL → LTR confirmé sur la page |
| Connexion citoyen, avocat et admin | Connexions de démonstration et restauration du profil après rechargement réussies. Le profil avocat correspond au rôle API `juriste`. Accès aux deux portails observé |
| Chikak en français | Articles 94 à 97, statut `needs_review`, score 71,33 %, revue requise |
| Consentement mutuel en arabe | Article 114, statut `needs_review`, score 75 %, revue requise |
| Khul | Premier essai HTTP 503. Au second essai, articles 115 à 120, statut `needs_review`, score 75,87 %, revue requise |
| Question hors périmètre | HTTP 503 aux deux essais. L’interface affiche une indisponibilité. Au second essai, le journal montre Groq HTTP 429, Gemini HTTP 404 et l’échec de la chaîne LLM |
| E-Filing et suivi | HTTP 201, ouverture du dossier par sa référence et affichage de la trace du dépôt |
| Médiation | HTTP 201 et procès-verbal de démonstration affiché |
| Audit d’un bail fictif | HTTP 200, article 33 de la loi 49-16 en source, revue humaine indiquée |

## Écarts constatés

- L’abstention hors périmètre avec score faible n’a pas pu être validée avec les fournisseurs réels. L’indisponibilité a été affichée comme telle.
- La réponse Chikak a explicitement signalé que des textes complémentaires étaient nécessaires. Le statut et le drapeau de revue reflètent cette limite, mais le score affiché provient encore de la similarité vectorielle. Le moteur n’a pas classé ce cas de réponse partielle comme une abstention complète.
- Les dossiers de revue de la démonstration étaient des exemples. Cette campagne n’a donc pas vérifié la création d’une nouvelle tâche HITL à partir d’un message de chat.

Les fichiers `capture/results.json` et `capture_retry/results.json` conservent les résultats sans requêtes authentifiées ni jetons. Les plans du MP4 qui montraient des coordonnées dans les données de démonstration ont été masqués.
