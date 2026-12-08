# AL-MOUSTACHAR — RAG EVALUATION PLAN

**Projet :** AL-MOUSTACHAR — Assistant Juridique Intelligent Marocain  
**Cadre méthodologique :** RAG Triad (TruLens / Ragas) adapté au droit marocain  

---

## 1. Métriques fondamentales d'évaluation RAG

Pour garantir qu'aucune réponse juridique ne repose sur une hallucination, l'évaluation s'articule autour de 4 axes mesurables :

```mermaid
flowchart TD
    subgraph RAG_Triad ["La Triade d'Évaluation RAG"]
        Q["Question Utilisateur"] -->|1. Context Relevance| C["Contexte Récupéré (Astra DB)"]
        C -->|2. Groundedness / Faithfulness| A["Réponse de l'Agent"]
        Q -->|3. Answer Relevance| A
    end
    A -->|4. Citation Precision| Sources["Sources Officielles Citées"]
```

1. **Context Relevance (Pertinence du contexte)** :
   - *Définition* : Les articles extraits d'Astra DB sont-ils directement applicables au problème juridique posé ?
   - *Seuil cible* : $\ge 0.85$.
2. **Groundedness / Faithfulness (Fidélité au texte)** :
   - *Définition* : Chaque affirmation de la réponse peut-elle être rattachée à un passage explicite des articles retournés ?
   - *Seuil cible* : $\ge 0.95$ (Critique : tolérance zéro sur l'invention de règles).
3. **Answer Relevance (Pertinence de la réponse)** :
   - *Définition* : La réponse traite-t-elle l'ensemble des aspects de la question sans digression hors sujet ?
   - *Seuil cible* : $\ge 0.90$.
4. **Citation Precision (Exactitude des citations)** :
   - *Définition* : Pourcentage de références juridiques citées (nom de code, numéro d'article) qui correspondent exactement aux documents officiels.
   - *Seuil cible* : **100 %**.

---

## 2. Jeu de test bilingue de référence (Golden Dataset)

Un jeu de 50 cas réels représentatifs est constitué pour valider automatiquement chaque version :
- **Cas 1 à 15 (Moudawana / Droit de la famille)** : Conditions du divorce (Chikak), garde des enfants (Hadana), pension alimentaire (Nafaqa), tutelle légale.
- **Cas 16 à 25 (Droit des obligations et contrats / DOC)** : Nullité du contrat, vices du consentement, clause pénale, force majeure.
- **Cas 26 à 35 (Droit commercial)** : Statut de la SARL, cession de parts, faillite et redressement judiciaire.
- **Cas 36 à 40 (Droit du travail)** : Licenciement abusif, indemnités de rupture, heures supplémentaires.
- **Cas 41 à 45 (Cas d'abstention obligatoire)** : Questions hors corpus marocain (ex: droit fiscal étranger) où le système doit refuser de répondre.
- **Cas 46 à 50 (Cas bilingues croisés)** : Questions posées en français dont les sources officielles ne sont disponibles qu'en arabe juridique (Fusha).
