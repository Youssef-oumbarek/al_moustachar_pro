# AGENT CARD — INHERITANCE AGENT (AL-MOUSTACHAR)

**Nom de l'agent :** `inheritance_calculator`  
**Version :** 1.0.0  
**Responsable technique :** Youssef Oumbarek & Antigravity  
**Cadre juridique :** Code de la Famille Marocain (Moudawana - Loi 70.03, Livre VI)  

---

## 1. Mission et Responsabilités
- Calculer et ventiler les quotes-parts successorales (Fard et Ta'sib) selon le rite malékite et la Moudawana.
- Déduire préalablement les dettes et charges de la succession (Article 322).
- Distinguer les épouses survivantes héritières des épouses divorcées non héritières.
- Calculer la base du problème (Asl al-Mas'ala) et affecter les montants nets en Dirhams marocains (MAD).
- Présenter les étapes mathématiques et les fondements coraniques avec avertissement d'orientation pédagogique.
- Si le cas est complexe (présence d'ascendants multiples, cas de réduction Awl ou de retour Radd), alerter et recommander la validation humaine ou adoulaire.

---

## 2. Entrées et Sorties

### Entrées
- `deceased_gender` : `"M"` ou `"F"`
- `total_assets` : Actif brut successoral (MAD)
- `debts` : Dettes et frais funéraires déductibles (MAD)
- `num_wives_married` / `num_wives_divorced`
- `num_sons` / `num_daughters`
- `has_father` / `has_mother`

### Sorties
- `gross_assets`, `debts`, `net_estate` (MAD)
- `problem_base` (ex: 24, 12, 6, 8)
- `heir_shares` : Liste d'héritiers avec parts fractionnaires, montants en MAD et fondement légal.
- `disclaimer` : Clause légale de non-substitution aux adouls et notaires.
