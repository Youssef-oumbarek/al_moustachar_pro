# AL-MOUSTACHAR — Data Schema v1.0

**Statut : PROVISOIRE — à faire valider par l'équipe (Ayman : persistance, Younes/Ayman : RAG, encadrante : décisions juridiques).**
**Source des faits :** `CORPUS_AUDIT_REPORT.md` (commit `0e49712`) et `DOCUMENT_MAPPING_REPORT.md`.
**Aucune table créée, aucune ingestion lancée** — ce document définit le modèle uniquement.

---

## 0. Principes de conception

1. **Préservation intégrale** : les champs originaux `reference` et `contenu` sont conservés
   tels quels (`source_reference`, `source_contenu`) et **jamais modifiés**. La normalisation
   est un **ajout**, pas une transformation destructrice.
2. **Normalisation indépendante et prudente** : `reference_original` → analyse décomposée en
   `unit_type` + `article_number` + `reference_normalized`. **Si la référence est ambiguë,
   aucun numéro n'est inventé** → `unit_type = 'ambiguous'`, `article_number = NULL`,
   `normalization_status = 'requires_manual_review'`.
3. **Traçabilité totale** : chaque entité porte sa provenance (chemin source, SHA-256 du
   fichier, batch d'ingestion). Rien n'est supprimé — les doublons sont conservés et marqués.
4. **Séparation FaQ / lois** : les 2 840 records FaQ (`{categorie, question, reponse, source}`)
   n'ont ni `reference` ni `contenu` → entité `FAQEntry` distincte, jamais fusionnée avec
   `LegalArticle`.
5. **Versions** : une loi peut exister en plusieurs versions (observé : 111.14, 112.14, 113.14,
   67.12, paires tmp §3 du mapping). Le modèle impose `DocumentVersion` — pas de version unique
   implicite.

---

## 1. Diagramme des relations (textuel)

```text
LegalDomain 1───N LegalDocument 1───N DocumentVersion 1───N LegalArticle
                          │                                      │
                          │ 1                                    │ N
                          └──────────── N IngestionLog           │
                                                                 │
FAQEntry (entité séparée, liée optionnellement à LegalDomain)    │
IngestionLog 1───N LegalDocument (traçabilité des batches)       │
LegalArticle N───1 ReferenceNormalization (colonnes intégrées)  ─┘
```

---

## 2. Entité `LegalDomain`

| Champ | Type | Contraintes | Description | Obligatoire |
|---|---|---|---|---|
| `domain_id` | `BIGSERIAL` | PK | Identifiant interne | ✅ |
| `domain_slug` | `VARCHAR(120)` | UNIQUE, NOT NULL | Slug stable, ex. `famille`, `civil` (déduit du dossier) | ✅ |
| `name_ar` | `VARCHAR(255)` | NOT NULL | Nom arabe du dossier, ex. `المادة الأسرية` (fait : 16 dossiers + racine) | ✅ |
| `name_fr` | `VARCHAR(255)` | NULL | Traduction française (à saisir humainement — ne pas inventer) | ❌ |
| `description` | `TEXT` | NULL | Description facultative | ❌ |
| `is_active` | `BOOLEAN` | DEFAULT TRUE | Désactivation sans suppression | — |

**Faits à couvrir** : 16 domaines nommés + la racine (4 fichiers tmp sans dossier).

**Règle** : le domaine est déduit du **dossier** (convention du corpus). Pour les 4 fichiers
tmp de la racine, un domaine `unclassified` est créé — jamais de domaine deviné.

---

## 3. Entité `LegalDocument`

Représente **une loi** (identité logique), indépendamment de ses versions.

| Champ | Type | Contraintes | Description | Obligatoire |
|---|---|---|---|---|
| `document_id` | `BIGSERIAL` | PK | Identifiant interne | ✅ |
| `document_uuid` | `UUID` | UNIQUE, DEFAULT `gen_random_uuid()` | Identifiant public (utilisé par LangGraph `SourceReference.document_id`) | ✅ |
| `domain_id` | `BIGSERIAL` | FK → `LegalDomain.domain_id` | Domaine d'origine | ✅ |
| `law_name` | `TEXT` | NOT NULL | Nom de la loi (issu du nom de fichier pour les fichiers nommés) | ✅ |
| `law_name_source` | `ENUM('filename','manual','pending')` | NOT NULL, DEFAULT `pending` | **Origine du nom** : `filename` (186 fichiers), `manual` (mapping validé), `pending` (25 tmp non validés) | ✅ |
| `document_type` | `ENUM('code','law','organic_law','decree','dahir','ministerial_order','regulation','protocol','unknown')` | NOT NULL, DEFAULT `unknown` | Type de texte (à déduire des noms : ظهير/قانون/قرار/مرسوم) | ✅ |
| `law_number` | `VARCHAR(50)` | NULL | Numéro officiel extrait du nom si présent (ex. `111.14`) — **NULL si ambigu** | ❌ |
| `is_referential` | `BOOLEAN` | DEFAULT FALSE | Marque les codes majeurs (Moudawana, code civil, code de commerce, code pénal…) | — |
| `created_at` | `TIMESTAMPTZ` | DEFAULT `now()` | Création de la fiche | — |
| `notes` | `TEXT` | NULL | Notes de validation humaine | ❌ |

**Contraintes d'unicité** :
- `UNIQUE (domain_id, law_name, document_type)` — deux lois du même domaine ne peuvent pas
  porter le même nom et le même type.
- **Exception maîtrisée** pour les paires en conflit de versions (111.14 dans deux dossiers) :
  soit un seul `LegalDocument` avec deux `LegalDomain` impossible (FK unique) → **décision
  requise** : soit la duplication est modélisée comme 2 documents liés par un champ
  `canonical_document_id` (FK self-reference, NULL par défaut), soit l'un des domaines est
  marqué erroné. **Recommandation** : champ `canonical_document_id` self-FK + table de
  correspondance — point à valider (voir §8).

---

## 4. Entité `DocumentVersion`

Une version concrète d'une loi (un fichier source).

| Champ | Type | Contraintes | Description | Obligatoire |
|---|---|---|---|---|
| `version_id` | `BIGSERIAL` | PK | Identifiant interne | ✅ |
| `document_id` | `BIGSERIAL` | FK → `LegalDocument.document_id` | Loi parente | ✅ |
| `source_relative_path` | `TEXT` | NOT NULL | Chemin original dans le ZIP (ex. `data loi maroc/المادة الأسرية/مدونة الأسرة.json`) — **fait préservé** | ✅ |
| `source_file_sha256` | `CHAR(64)` | NOT NULL | Empreinte SHA-256 du fichier d'origine (détection de doublons exacts) | ✅ |
| `source_filename` | `TEXT` | NOT NULL | Nom de fichier original (ex. `tmpB118.json`) | ✅ |
| `version_label` | `VARCHAR(120)` | NOT NULL | Ex. `source-original`, `v2024-amendee` — initial : `source-original` | ✅ |
| `is_current_version` | `BOOLEAN` | DEFAULT FALSE | Version de référence pour les réponses (arbitrage humain requis pour les conflits) | — |
| `publication_date` | `DATE` | NULL | **Ne jamais inventer** — NULL si inconnu | ❌ |
| `effective_date` | `DATE` | NULL | Date d'entrée en vigueur — NULL si inconnue | ❌ |
| `official_source_url` | `TEXT` | NULL | Lien Bulletin officiel / BOM — NULL si inconnu | ❌ |
| `language` | `ENUM('ar','fr','mixed')` | NOT NULL, DEFAULT `ar` | Langue du texte (fait : 100 % arabe pour les lois) | ✅ |
| `file_size_bytes` | `BIGINT` | NOT NULL | Taille du fichier source (fait observé) | ✅ |
| `article_count` | `INTEGER` | NULL | Nombre de records du fichier (contrôle de cohérence post-ingestion) | ❌ |
| `ingestion_log_id` | `BIGSERIAL` | FK → `IngestionLog.log_id` | Batch d'ingestion | ✅ |
| `ingested_at` | `TIMESTAMPTZ` | DEFAULT `now()` | Horodatage | — |
| `status` | `ENUM('pending','validated','rejected','quarantined')` | NOT NULL, DEFAULT `pending` | Rien n'entre en production sans validation | ✅ |

**Contraintes d'unicité** :
- `UNIQUE (document_id, source_file_sha256)` — impossible d'ingérer deux fois le même fichier
  dans la même loi (les 3 groupes de doublons exacts sont ainsi traçables).
- `UNIQUE (source_relative_path)` — une version = un chemin source.

---

## 5. Entité `LegalArticle`

**Champs originaux préservés + normalisation indépendante.**

| Champ | Type | Contraintes | Description | Obligatoire |
|---|---|---|---|---|
| `article_id` | `BIGSERIAL` | PK | Identifiant interne | ✅ |
| `version_id` | `BIGSERIAL` | FK → `DocumentVersion.version_id` | Version d'appartenance | ✅ |
| `record_index` | `INTEGER` | NOT NULL | Position du record dans le fichier JSON (ex. index 880 de `tmpB118`) | ✅ |
| **`source_reference`** | `TEXT` | NOT NULL | **Champ original `reference` — préservé tel quel** (ex. `المادة الأولى`, `المادة 47-2`, `الفصل 737-1`, `المادة 49 (تتمة)`) | ✅ |
| **`source_contenu`** | `TEXT` | NOT NULL | **Champ original `contenu` — préservé tel quel** (Unicode arabe intact) | ✅ |
| `unit_type` | `ENUM('article','chapter','section','paragraph','continuation','ambiguous')` | NOT NULL | Type d'unité déduit : `المادة`→article, `الفصل`→chapter, `البند`→paragraph, `تتمة`→continuation | ✅ |
| `article_number` | `INTEGER` | NULL | **Numérique normalisé. NULL si ambigu** (jamais inventé) | ❌ |
| `sub_number` | `INTEGER` | NULL | Suffixe `-k` (ex. `المادة 47-2` → 47/2) | ❌ |
| `is_repeated` | `BOOLEAN` | DEFAULT FALSE | Référence `مكررة` observée (ex. `المادة الأولى مكررة`) | — |
| `is_continuation` | `BOOLEAN` | DEFAULT FALSE | Référence `تتمة` (suite d'article) | — |
| `reference_normalized` | `VARCHAR(150)` | NOT NULL | Forme canonique : `art:47.2#doc_uuid` · `chap:737#doc_uuid` · `cont:2#doc_uuid` · `ambig:idx880#doc_uuid` | ✅ |
| `normalization_status` | `ENUM('normalized','repeated','continuation','ambiguous','requires_manual_review')` | NOT NULL | **`ambiguous` ou `requires_manual_review` ⇒ `article_number` reste NULL** | ✅ |
| `char_count` | `INTEGER` | NOT NULL | Longueur de `source_contenu` (contrôle qualité) | ✅ |
| `has_arabic_script` | `BOOLEAN` | NOT NULL | Contrôle automatique (fait : 0 article sans arabe pour la Moudawana) | ✅ |
| `embedding_status` | `ENUM('pending','embedded','failed','excluded')` | NOT NULL, DEFAULT `pending` | Préparation future (aucun embedding généré à ce stade) | ✅ |

**Contraintes d'unicité** :
- `UNIQUE (version_id, source_reference, record_index)` — le record est toujours unique ;
  une référence dupliquée **dans le même fichier** (fait : `الفصل 987` ×2 dans `قانون
  الالتزامات والعقود`) reste possible au niveau `source_reference` mais est distinguée par
  `record_index` et marquée `requires_manual_review`.
- `UNIQUE (version_id, reference_normalized)` — impossible si deux refs ambiguës tombent sur
  la même forme canonique → ces lignes prennent `ambig:idx{record_index}#...` (unicité
  garantie sans inventer de numéro).

**Faits couverts par la normalisation** (distribution mesurée dans l'audit) :

| Pattern observé | Exemple | `unit_type` | `article_number` |
|---|---|---|---|
| `المادة N` | `المادة 5` | article | 5 |
| `المادة N-k` | `المادة 47-2` | article | 47 (+ sub 2) |
| `المادة N (تتمة)` | `المادة 49 (تتمة)` | continuation | 49 (+ is_continuation) |
| `المادة N مكررة` | `المادة N المكررة` | article | N (+ is_repeated) |
| `المادة الأولى` (littéral) | `المادة الأولى` | article | 1 (mapping littéral→1 **uniquement** si non ambigu) |
| `المادة + texte additionnel` | `المادة 49 suite et fin` | ambiguous | **NULL** |
| `الفصل N` | `الفصل 737` | chapter | 737 |
| `الفصل N-N` | `الفصل 737-1` | chapter | 737 (+ sub 1) |
| `البند N من الجدول` | `البند 3` | paragraph | 3 |
| Référence non numérique / illisible | — | ambiguous | **NULL** |

**Règle d'or** : `reference_normalized` est généré uniquement quand l'analyse est certaine.
Toute incertitude → `unit_type='ambiguous'`, `article_number=NULL`, `requires_manual_review`.

---

## 6. Entité `IngestionLog`

| Champ | Type | Contraintes | Description | Obligatoire |
|---|---|---|---|---|
| `log_id` | `BIGSERIAL` | PK | Identifiant | ✅ |
| `batch_id` | `UUID` | UNIQUE, DEFAULT `gen_random_uuid()` | Un lot d'ingestion | ✅ |
| `started_at` / `finished_at` | `TIMESTAMPTZ` | NOT NULL / NULL | Fenêtre d'exécution | ✅ / ❌ |
| `triggered_by` | `VARCHAR(120)` | NOT NULL | Opérateur ou job | ✅ |
| `files_total` / `files_succeeded` / `files_failed` | `INTEGER` | NOT NULL | Compteurs (faits attendus : 206 fichiers lois + 5 FaQ) | ✅ |
| `articles_total` / `articles_valid` / `articles_flagged` | `INTEGER` | NOT NULL | Compteurs (attendus ≈ 14 417 / 14 412 / 5 contenو) | ✅ |
| `config_json` | `JSONB` | NOT NULL | Paramètres (chemins, règles de normalisation, version du schéma) | ✅ |
| `errors_json` | `JSONB` | NOT NULL, DEFAULT `'[]'` | Journal d'erreurs structuré (jamais de secret ni de donnée personnelle) | ✅ |
| `schema_version` | `VARCHAR(20)` | NOT NULL, DEFAULT `'1.0'` | Version du présent schéma | ✅ |

---

## 7. Entité `FAQEntry` (séparée des lois)

| Champ | Type | Contraintes | Description | Obligatoire |
|---|---|---|---|---|
| `faq_id` | `BIGSERIAL` | PK | Identifiant | ✅ |
| `source_file` | `TEXT` | NOT NULL | Fichier d'origine (`FaQ/CIN.json`, `FaQ/faq_data.json`…) | ✅ |
| `record_index` | `INTEGER` | NOT NULL | Position dans le fichier | ✅ |
| `question` | `TEXT` | NOT NULL | Champ original (faits : 2 754 records avec `categorie`, 45 sans, 41 sans) | ✅ |
| `reponse` | `TEXT` | NOT NULL | Champ original | ✅ |
| `categorie` | `TEXT` | NULL | **NULL dans 45 records** (variantes de clés observées) | ❌ |
| `source_label` | `TEXT` | NULL | Champ original `source` (ex. `CNIE_Service`, `CNSS_FAQ`) — absent de 41 records | ❌ |
| `language` | `ENUM('ar','fr','darija','mixed')` | NULL | Observé : darija et français — détection à l'ingestion | ❌ |
| `is_legal_reference` | `BOOLEAN` | DEFAULT FALSE | **Toujours FALSE pour la v1** : une FaQ n'est pas un article citable (règle F-03/F-04) | — |
| `embedding_status` | `ENUM('pending','embedded','failed','excluded')` | DEFAULT `pending` | Pipeline RAG séparé | — |

**Contrainte** : `UNIQUE (source_file, record_index)`. Les FaQ sont **exclues de
`LegalArticle`** et ne pourront jamais être citées comme source juridique par LangGraph
(les `SourceReference` ne référencent que `document_uuid` + `article_id`).

---

## 8. Relations et intégrité (résumé)

| Relation | Type | Intégrité |
|---|---|---|
| `LegalDomain` → `LegalDocument` | 1-N | FK `domain_id` |
| `LegalDocument` → `DocumentVersion` | 1-N | FK `document_id` |
| `DocumentVersion` → `LegalArticle` | 1-N | FK `version_id` |
| `IngestionLog` → `DocumentVersion` | 1-N | FK `ingestion_log_id` |
| `LegalDocument` → `LegalDocument` (canonique) | self-FK | `canonical_document_id` NULL par défaut (doublons inter-domaines) |
| `FAQEntry` | autonome | aucune FK vers les lois |

**Suppression** : `ON DELETE RESTRICT` partout — aucun document, version ou article ne peut
être supprimé par cascade (exigence : ne supprimer aucun document).

---

## 9. Pont avec l'orchestration LangGraph (contrat Youssef ↔ Ayman)

Le modèle `SourceReference` de `orchestration/state.py` (Tâche 0) s'alimentera ainsi :

| `SourceReference` (LangGraph) | Source SQL |
|---|---|
| `document_id` | `LegalDocument.document_uuid` |
| `document_title` | `LegalDocument.law_name` |
| `article_reference` | `LegalArticle.source_reference` (forme originale, affichage) |
| `content_excerpt` | `LegalArticle.source_contenu` (extrait vérbatim, jamais fabriqué) |
| `language` | `DocumentVersion.language` |
| `source_url` | `DocumentVersion.official_source_url` (NULL si inconnu) |

**Condition d'inclusion dans les réponses** : uniquement les articles de versions
`status='validated'` ET `is_current_version=TRUE` — évite de citer une version obsolète
(fait : 4 paires de versions en conflit observées).

---

## 10. Décisions et points à valider

| # | Décision | Statut |
|---|---|---|
| 1 | Normalisation prudente (`ambiguous` ⇒ pas de numéro) | Recommandation forte — à valider |
| 2 | Conflits inter-domaines modélisés par `canonical_document_id` (self-FK) vs domaine erroné | **À arbitrer** (111.14/112.14/113.14/67.12 + paires tmp) |
| 3 | `is_current_version` attribué humainement pour les 4 paires de versions | **À arbitrer** |
| 4 | Les 25 tmp restent `law_name_source='pending'` jusqu'à validation du mapping | Appliqué par défaut |
| 5 | FaQ exclues des sources citables en v1 | Recommandation forte — à valider avec Younes/Samia |
| 6 | Traduction française des domaines saisie humainement, jamais générée | Appliqué |
| 7 | Correction des 5 records `contenو` | À l'étape ingestion, avec journalisation dans `IngestionLog.errors_json` |
| 8 | `المادة 139` absente de la Moudawana (399/400) | Vérification juridique à faire (article inexistant vs perte de collecte) |
