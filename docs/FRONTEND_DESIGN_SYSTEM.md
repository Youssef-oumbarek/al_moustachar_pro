# AL-MOUSTACHAR — FRONTEND DESIGN SYSTEM & UI/UX

**Projet :** AL-MOUSTACHAR — Assistant Juridique Intelligent Marocain  
**Responsable :** Samia (Frontend Engineer & Functional Design)  
**Inspiration :** Standards LegalTech modernes & Mostachari.ma (conformément à la vidéo `demo_PFF.mp4`)  

---

## 1. Principes de Design et Ergonomie

1. **Bilinguisme natif et Bidirectionnalité (LTR / RTL)** :
   - Mode Français : LTR, typographie `Inter`.
   - Mode Arabe : RTL (`dir="rtl"`), typographie arabe élégante `Noto Sans Arabic` ou `Amiri`.
2. **Souveraineté visuelle LegalTech** :
   - Couleurs institutionnelles rassurantes : Bleu Nuit profond (`#0f172a`), Vert Émeraude subtil pour les validations (`#059669`), Beige / Papier pour les arrière-plans d'actes juridiques (`#f8fafc`).
   - Clarté typographique évitant toute ambiguïté sur les numéros d'articles et de dahirs.
3. **Cartes de Citations Légales (Source Cards)** :
   - Chaque réponse juridique est accompagnée d'un volet déroulant présentant les extraits authentiques avec badge d'autorité officielle (Code, Dahir, Décret).
4. **Calculateur Successoral Interactif** :
   - Formulaire progressif structuré : Défunt (Sexe, Actif, Dettes) → Conjoints (par épouse avec statut mariée/divorcée) → Descendants (Fils, Filles) → Ascendants (Père, Mère) → Base du problème (ex: 24) et répartition détaillée en MAD.

---

## 2. Palette de couleurs et Composants UI (Tailwind)

```css
/* Thème AL-MOUSTACHAR */
:root {
  --primary-navy: #0f172a;       /* En-tête, boutons principaux */
  --primary-accent: #1e3a8a;     /* Liens, sélections actives */
  --legal-gold: #b45309;         /* Badges de références officielles */
  --bg-app: #f8fafc;             /* Arrière-plan général clair */
  --surface-card: #ffffff;       /* Cartes de messages et formulaires */
  --border-subtle: #e2e8f0;      /* Séparateurs */
  --text-primary: #0f172a;       /* Texte principal */
  --text-muted: #64748b;         /* Métadonnées et disclaimers */
}
```

---

## 3. Disclaimers et Avertissements Juridiques Obligatoires

En pied de chaque interface de chat :
> "AL-MOUSTACHAR fournit une orientation documentaire basée sur les textes officiels du Royaume du Maroc et ne remplace pas la consultation d'un avocat, notaire ou adoul assermenté."
