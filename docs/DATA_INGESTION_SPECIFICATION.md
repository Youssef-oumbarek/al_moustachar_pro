# AL-MOUSTACHAR — DATA INGESTION SPECIFICATION

**Projet :** AL-MOUSTACHAR — Assistant Juridique Intelligent Marocain  
**Corpus source :** `AL-MOUSTACHAR_DATA.zip` (211 fichiers JSON, 14 417 lois, 2 840 FAQ)  
**Base cible :** DataStax Astra DB  

---

## 1. Règles d'ingestion et préservation des sources

1. **Aucune altération du texte officiel** : Le contenu textuel original est stocké intact dans `source_contenu` et la référence originale dans `reference_original`.
2. **Correction des coquilles de schéma** : Pour les 5 enregistrements contenant la clé fautive `contenو` (avec waw au lieu de u) identifiés lors de l'audit, la clé est lue et normalisée sans modifier le fichier JSON physique source.
3. **Idempotence totale** : L'ID de chaque document inséré est déterminé de façon déterministe par hachage SHA-256 (`doc_id + article_reference`). Une relance du script ne génère aucun doublon.
4. **Gestion des fichiers temporaires `tmp*.json`** : Les 25 fichiers `tmp` sont ingérés avec le marqueur `law_name_source: "pending"` et `needs_manual_review: true`.

---

## 2. Déroulement du pipeline d'ingestion

```mermaid
flowchart TD
    Zip["AL-MOUSTACHAR_DATA.zip"] --> Extractor["Extraction en lecture seule"]
    Extractor --> Classifier{"Lois ou FAQ ?"}
    
    Classifier -->|Structure reference/contenu| LawParser["Parser Juridique"]
    Classifier -->|Structure question/reponse| FAQParser["Parser FAQ Administrative"]
    
    LawParser --> Cleaner["Nettoyage & Correction (contenو -> contenu)"]
    Cleaner --> MetadataEnricher["Enrichissement (Domaine, Loi, N° Article)"]
    
    MetadataEnricher --> Chunker["Chunker (1 Chunk = 1 Article)"]
    Chunker --> Batcher["Lot de 50 articles"]
    
    Batcher --> Embedder["Astra Vectorize ($vectorize)"]
    Embedder --> AstraUpsert["Upsert dans legal_articles_vectorize (Astra DB)"]
    
    FAQParser --> FAQBatcher["Lot de 50 FAQs"]
    FAQBatcher --> FAQEmbedder["Astra Vectorize ($vectorize)"]
    FAQEmbedder --> AstraFAQUpsert["Upsert dans faq_entries_vectorize (Astra DB)"]
    
    AstraUpsert --> Reporter["Rapport d'ingestion final"]
    AstraFAQUpsert --> Reporter
```

---

## 3. Stratégie de Chunking

- **Articles de lois standard** : 1 chunk = 1 article complet. Les articles du droit marocain sont majoritairement courts à moyens (50 à 400 mots), ce qui préserve l'intégrité de la règle de droit et son contexte.
- **Articles exceptionnellement longs (> 2 500 tokens)** : Découpage au niveau des alinéas numérotés en répétant le préfixe contextuel : `[Loi X, Article Y - Alinéa Z]`.
