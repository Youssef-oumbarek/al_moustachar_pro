# AL-MOUSTACHAR — Database Design v1.0 (PostgreSQL + pgvector)

**Statut : PROVISOIRE — conception à valider avant implémentation (propriétaire : Ayman, avec Youssef pour le contrat d'orchestration).**
**Conformité :** cahier des charges global §5 (PostgreSQL), §9.3 (métadonnées minimales), §10 (sécurité).
**Rien n'est créé à ce stade** : aucune table, aucune connexion, aucun embedding — ce document est le plan.

---

## 1. Principes d'architecture

1. **Séparation stricte des préoccupations** :
   - **Données structurées** (source de vérité juridique) : schéma `legal` — normalisé,
     contraint, traçable, citable.
   - **Vecteurs** (index de recherche) : schéma `search` — dérivés, régénérables à volonté,
     **jamais source de vérité**. Un vecteur perdu peut être recalculé depuis `legal` ;
     l'inverse est faux.
2. **Une seule implémentation de base** : PostgreSQL 16+ avec l'extension `pgvector`
   (alternative Qdrant maintenue en option tant que la décision d'équipe n'est pas actée —
   cahier §5 « Point de décision »).
3. **Aucune suppression en cascade** : `ON DELETE RESTRICT` sur toutes les FK du schéma `legal`.
4. **Unicode** : collation et encodage `UTF8` obligatoires (texte arabe 100 % préservé).

---

## 2. Organisation des schémas

```text
PostgreSQL (database: al_moustachar, UTF8)
│
├── schéma legal              ← données structurées (source de vérité)
│   ├── legal_domain
│   ├── legal_document        (+ self-FK canonical_document_id)
│   ├── document_version      (+ sha256, chemin source, dates si connues)
│   ├── legal_article         (+ source_reference / source_contenu préservés)
│   ├── faq_entry             (entité séparée — jamais citable comme loi)
│   ├── ingestion_log         (traçabilité des batches)
│   └── reference_review      (file de revue manuelle des références ambiguës)
│
├── schéma search             ← vecteurs et index de recherche (dérivés)
│   ├── article_embedding     (pgvector — 1 ligne par article indexé)
│   ├── faq_embedding         (pipeline séparé)
│   └── embedding_meta        (modèle, dimension, coût, statut)
│
└── extension: vector (pgvector)
```

---

## 3. Schéma `legal` — tables prévues (DDL indicatif, NON exécuté)

### 3.1 `legal.legal_domain`

```sql
-- INDICATIF — à ne pas exécuter tant que la conception n'est pas validée
CREATE TABLE legal.legal_domain (
    domain_id      BIGSERIAL PRIMARY KEY,
    domain_slug    VARCHAR(120) NOT NULL UNIQUE,
    name_ar        VARCHAR(255) NOT NULL,
    name_fr        VARCHAR(255),
    is_active      BOOLEAN NOT NULL DEFAULT TRUE
);
```

### 3.2 `legal.legal_document`

```sql
CREATE TABLE legal.legal_document (
    document_id            BIGSERIAL PRIMARY KEY,
    document_uuid          UUID NOT NULL DEFAULT gen_random_uuid() UNIQUE,
    domain_id              BIGINT NOT NULL REFERENCES legal.legal_domain(domain_id) ON DELETE RESTRICT,
    law_name               TEXT NOT NULL,
    law_name_source        TEXT NOT NULL DEFAULT 'pending'
                           CHECK (law_name_source IN ('filename','manual','pending')),
    document_type          TEXT NOT NULL DEFAULT 'unknown'
                           CHECK (document_type IN ('code','law','organic_law','decree',
                                   'dahir','ministerial_order','regulation','protocol','unknown')),
    law_number             VARCHAR(50),
    canonical_document_id  BIGINT REFERENCES legal.legal_document(document_id) ON DELETE RESTRICT,
    is_referential         BOOLEAN NOT NULL DEFAULT FALSE,
    notes                  TEXT,
    created_at             TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (domain_id, law_name, document_type)
);
CREATE INDEX idx_legal_document_domain ON legal.legal_document(domain_id);
CREATE INDEX idx_legal_document_canonical ON legal.legal_document(canonical_document_id);
CREATE INDEX idx_legal_document_uuid ON legal.legal_document(document_uuid);
```

### 3.3 `legal.document_version`

```sql
CREATE TABLE legal.document_version (
    version_id           BIGSERIAL PRIMARY KEY,
    document_id          BIGINT NOT NULL REFERENCES legal.legal_document(document_id) ON DELETE RESTRICT,
    source_relative_path TEXT NOT NULL UNIQUE,
    source_file_sha256   CHAR(64) NOT NULL,
    source_filename      TEXT NOT NULL,
    version_label        VARCHAR(120) NOT NULL DEFAULT 'source-original',
    is_current_version   BOOLEAN NOT NULL DEFAULT FALSE,
    publication_date     DATE,          -- NULL si inconnu : jamais inventé
    effective_date       DATE,          -- NULL si inconnu : jamais inventé
    official_source_url  TEXT,
    language             TEXT NOT NULL DEFAULT 'ar'
                         CHECK (language IN ('ar','fr','mixed')),
    file_size_bytes      BIGINT NOT NULL CHECK (file_size_bytes > 0),
    article_count        INTEGER CHECK (article_count >= 0),
    ingestion_log_id     BIGINT NOT NULL REFERENCES legal.ingestion_log(log_id) ON DELETE RESTRICT,
    ingested_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    status               TEXT NOT NULL DEFAULT 'pending'
                         CHECK (status IN ('pending','validated','rejected','quarantined')),
    UNIQUE (document_id, source_file_sha256)
);
CREATE INDEX idx_doc_version_document ON legal.document_version(document_id);
CREATE INDEX idx_doc_version_sha ON legal.document_version(source_file_sha256);
CREATE INDEX idx_doc_version_current ON legal.document_version(document_id, is_current_version)
       WHERE is_current_version = TRUE;
```

### 3.4 `legal.legal_article`

```sql
CREATE TABLE legal.legal_article (
    article_id           BIGSERIAL PRIMARY KEY,
    version_id           BIGINT NOT NULL REFERENCES legal.document_version(version_id) ON DELETE RESTRICT,
    record_index         INTEGER NOT NULL CHECK (record_index >= 0),
    source_reference     TEXT NOT NULL,        -- champ original préservé
    source_contenu       TEXT NOT NULL,        -- champ original préservé
    unit_type            TEXT NOT NULL
                         CHECK (unit_type IN ('article','chapter','section','paragraph',
                                 'continuation','ambiguous')),
    article_number       INTEGER,              -- NULL si ambigu (jamais inventé)
    sub_number           INTEGER,
    is_repeated          BOOLEAN NOT NULL DEFAULT FALSE,
    is_continuation      BOOLEAN NOT NULL DEFAULT FALSE,
    reference_normalized VARCHAR(150) NOT NULL,
    normalization_status TEXT NOT NULL
                         CHECK (normalization_status IN ('normalized','repeated','continuation',
                                 'ambiguous','requires_manual_review')),
    char_count           INTEGER NOT NULL CHECK (char_count > 0),
    has_arabic_script    BOOLEAN NOT NULL,
    embedding_status     TEXT NOT NULL DEFAULT 'pending'
                         CHECK (embedding_status IN ('pending','embedded','failed','excluded')),
    UNIQUE (version_id, source_reference, record_index)
);
CREATE INDEX idx_article_version ON legal.legal_article(version_id);
CREATE INDEX idx_article_normalized ON legal.legal_article(reference_normalized);
CREATE INDEX idx_article_number ON legal.legal_article(version_id, article_number)
       WHERE article_number IS NOT NULL;
CREATE INDEX idx_article_review ON legal.legal_article(version_id, normalization_status)
       WHERE normalization_status IN ('ambiguous','requires_manual_review');
-- Recherche plein-texte bilingue (préparation RAG hybride)
CREATE INDEX idx_article_fts ON legal.legal_article
       USING GIN (to_tsvector('arabic', source_contenu));
```

### 3.5 `legal.reference_review` (file de revue manuelle)

```sql
CREATE TABLE legal.reference_review (
    review_id    BIGSERIAL PRIMARY KEY,
    article_id   BIGINT NOT NULL REFERENCES legal.legal_article(article_id) ON DELETE RESTRICT,
    reason       TEXT NOT NULL,          -- ex. 'duplicate reference الفصل 987', 'contenو typo'
    reviewed_by  VARCHAR(120),           -- NULL tant que non traité
    decision     TEXT CHECK (decision IN ('pending','fixed','kept_as_is','excluded')),
    decided_at   TIMESTAMPTZ,
    UNIQUE (article_id)
);
```

### 3.6 `legal.faq_entry`

```sql
CREATE TABLE legal.faq_entry (
    faq_id        BIGSERIAL PRIMARY KEY,
    source_file   TEXT NOT NULL,
    record_index  INTEGER NOT NULL CHECK (record_index >= 0),
    question      TEXT NOT NULL,
    reponse       TEXT NOT NULL,
    categorie     TEXT,                   -- NULL dans 45 records (fait)
    source_label  TEXT,                   -- absent de 41 records (fait)
    language      TEXT CHECK (language IN ('ar','fr','darija','mixed')),
    is_legal_reference BOOLEAN NOT NULL DEFAULT FALSE,  -- toujours FALSE en v1
    UNIQUE (source_file, record_index)
);
```

### 3.7 `legal.ingestion_log`

```sql
CREATE TABLE legal.ingestion_log (
    log_id           BIGSERIAL PRIMARY KEY,
    batch_id         UUID NOT NULL DEFAULT gen_random_uuid() UNIQUE,
    started_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at      TIMESTAMPTZ,
    triggered_by     VARCHAR(120) NOT NULL,
    files_total      INTEGER NOT NULL DEFAULT 0,
    files_succeeded  INTEGER NOT NULL DEFAULT 0,
    files_failed     INTEGER NOT NULL DEFAULT 0,
    articles_total   INTEGER NOT NULL DEFAULT 0,
    articles_valid   INTEGER NOT NULL DEFAULT 0,
    articles_flagged INTEGER NOT NULL DEFAULT 0,
    config_json      JSONB NOT NULL,
    errors_json      JSONB NOT NULL DEFAULT '[]',
    schema_version   VARCHAR(20) NOT NULL DEFAULT '1.0'
);
```

---

## 4. Schéma `search` — vecteurs (pgvector)

### 4.1 `search.article_embedding`

```sql
CREATE EXTENSION IF NOT EXISTS vector;  -- pgvector, à installer par Ayman

CREATE TABLE search.article_embedding (
    embedding_id   BIGSERIAL PRIMARY KEY,
    article_id     BIGINT NOT NULL UNIQUE
                   REFERENCES legal.legal_article(article_id) ON DELETE RESTRICT,
    model_name     VARCHAR(120) NOT NULL,      -- ex. 'bge-m3', 'multilingual-e5'
    dimension      INTEGER NOT NULL,
    embedding      vector(1024) NOT NULL,      -- dimension fixée par le modèle choisi
    embedded_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (article_id, model_name)
);
-- Index HNSW (recherche approximative rapide)
CREATE INDEX idx_article_embedding_hnsw ON search.article_embedding
       USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64);
```

### 4.2 Règles d'intégrité `legal` ⇄ `search`

1. **FK unidirectionnelle** : `search.article_embedding.article_id → legal.legal_article`.
   Le schéma `search` ne peut jamais créer de donnée juridique.
2. **Idempotence** : réexécuter l'embedding d'un article = `UPDATE` de la ligne existante
   (contrainte `UNIQUE (article_id, model_name)`).
3. **Versionnement du modèle** : le changement de modèle d'embedding → nouveau `model_name`,
   coexistence des lignes, bascule de lecture contrôlée. Aucune donnée `legal` n'est touchée.
4. **Cohérence des citations** : LangGraph ne cite que des articles dont le couple
   (`document_version.status='validated'`, `is_current_version=TRUE`) est vrai — quelle que
   soit la manière dont le passage a été retrouvé (vecteur ou filtre SQL).

### 4.3 Stratégie d'embedding future (proposition, à valider par l'équipe)

| Étape | Contenu | Décision requise |
|---|---|---|
| Modèle | Embedding multilingue AR/FR (ex. `bge-m3`, `multilingual-e5`) — **choix ouvert** | Équipe (benchmark comparatif exigé par le cahier §5) |
| Chunking | **1 article = 1 chunk par défaut** (articles déjà atomiques, taille max observée 720 o pour la Moudawana) ; chunk supplémentaire « article + titre de loi » pour le contexte | Youssef/Ayman |
| Filtres de recherche | `domain_id`, `document_uuid`, `language`, `is_current_version` (métadonnées SQL attachées à chaque résultat) | Younes (service RAG) |
| Recherche hybride | Vecteur (HNSW, cosine) + plein-texte (`to_tsvector('arabic', …)`), fusion par rang | Ayman |
| Quoi ingérer en premier | Versions `validated` uniquement → Moudawana (399 articles, 0 anomalie) comme lot pilote | Équipe |

---

## 5. Index — récapitulatif et justification

| Index | Table | Justification |
|---|---|---|
| `UNIQUE (document_id, source_file_sha256)` | document_version | Empêche la double ingestion d'un même fichier (détection des 3 doublons exacts) |
| `UNIQUE (version_id, source_reference, record_index)` | legal_article | Unicité du record ; tolère les refs dupliquées réelles (الفصل 987 ×2) avec revue |
| `idx_article_number (WHERE article_number IS NOT NULL)` | legal_article | Recherche par numéro d'article (citations LangGraph) — partiel, exclut les ambiguïtés |
| `idx_article_review (WHERE normalization_status IN …)` | legal_article | File de travail des refs ambiguës (partiel) |
| `idx_doc_version_current (WHERE is_current_version)` | document_version | Sélection rapide des versions courantes |
| GIN `to_tsvector('arabic')` | legal_article | Recherche plein-texte arabe (RAG hybride) |
| HNSW `vector_cosine_ops` | article_embedding | Recherche sémantique rapide (~14 400 articles) |

---

## 6. Contraintes d'intégrité et qualité

1. **CHECK** : `char_count > 0` (aucun contenu vide en base — les 0 vides du corpus sont
   rejetés à l'ingestion), `record_index >= 0`, statuts fermés par CHECK/ENUM.
2. **Invariant normalisation** : `normalization_status='ambiguous' ⇒ article_number IS NULL`
   (contrainte CHECK à ajouter au moment de l'implémentation).
3. **Invariant version validée** : un `DocumentVersion` ne peut pas être `validated` si son
   `Document` a `law_name_source='pending'` (contrainte applicative — à implémenter dans le
   pipeline, pas en SQL pur).
4. **Traçabilité** : tout `legal_article` est joignable à son `IngestionLog` via
   `version_id → ingestion_log_id` (provenance reconstituable à 100 %).
5. **Aucun DELETE applicatif** : le pipeline n'exécute jamais `DELETE` sur `legal.*` ;
   les erreurs marquent les lignes (`status='rejected'/'quarantined'`, `reference_review`).

---

## 7. Sécurité et conformité (cahier §10)

- Secrets dans `.env` / gestionnaire de secrets ; `DATABASE_URL` jamais committé.
- Rôles PostgreSQL dédiés : `ingestor` (écriture legal+search), `api_reader` (lecture), pas
  de superuser applicatif.
- Journalisation sans donnée personnelle (`errors_json` limité aux codes techniques).
- Sauvegardes `pg_dump` chiffrées + rétention à définir (décision équipe).

---

## 8. Points nécessitant une validation humaine avant implémentation

| # | Point | Qui décide |
|---|---|---|
| 1 | PostgreSQL+pgvector vs Qdrant (décision finale de la base vectorielle) | Équipe (prototype comparatif exigé) |
| 2 | Dimension d'embedding et modèle (multilingue AR/FR) | Équipe après benchmark |
| 3 | Règle `is_current_version` pour les 4 paires de versions en conflit | Encadrante + équipe |
| 4 | Modélisation des doublons inter-domaines (`canonical_document_id`) | Ayman + Youssef |
| 5 | Contenu du lot pilote d'ingestion (Moudawana recommandée : 399 articles propres) | Équipe |
| 6 | Politique de rétention/sauvegarde | Ayman |
| 7 | FaQ : ingestion en v1 ou report ? (2 840 records, 2 anomalies de clés) | Équipe |

---

## 9. Ordre d'implémentation prévu (après autorisation)

1. Migration 001 : extension `vector`, schémas `legal` + `search`, tables `legal_domain`,
   `legal_document`, `ingestion_log`, `document_version`, `legal_article`, `reference_review`,
   `faq_entry` (+ index et CHECK).
2. Script d'ingestion **lecture seule du corpus** → INSERT avec journalisation complète.
3. Lot pilote : Moudawana (399 articles) → validation des invariants.
4. Correction des 5 records `contenو` via `reference_review` (jamais en silence).
5. File de revue des références ambiguës → validation humaine.
6. (Plus tard) embeddings `search.article_embedding` — uniquement après validation du lot 3.
