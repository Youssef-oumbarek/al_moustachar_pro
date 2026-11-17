# AL-MOUSTACHAR — Rapport d'audit du corpus juridique

> Audit **en lecture seule** réalisé sur une copie extraite du ZIP `AL-MOUSTACHAR_DATA.zip`
> (2 193 549 octets — 17/11/2026). Aucun fichier du corpus n'a été modifié, supprimé ou déplacé.
> Aucune ingestion, aucun embedding, aucune base de données. Date d'audit : 17/11/2026.

## 1. Synthèse générale

| Indicateur | Valeur |
|---|---|
| Domaines (dossiers, racine incl.) | **17** |
| Fichiers JSON au total | **211** |
| Fichiers de lois (hors FaQ) | **206** — valides : **200**, invalides : **6** (dont 6 vides) |
| Fichiers FaQ | **5** — records : **2840** (structure différente : `question/reponse/source/categorie`) |
| Lois uniques (noms de fichiers distincts) | **204** — mais **7 noms** existent dans plusieurs dossiers (voir §6) |
| Articles de loi (enregistrements hors FaQ) | **14417** |
| Articles exploitables (`reference` + `contenu` non vides) | **14412** |
| Références dupliquées intra-fichier | **1** |
| Fichiers en double exact (même SHA-256) | **3** groupes |
| Fichiers temporaires `tmp*.json` | **25** |

**Moudawana identifiée — nombre d'articles à confirmer** *(correction du 17/11/2026, remplace la
conclusion erronée « Moudawana absente »)* : le Code de la famille marocain est présent sous le
nom `المادة الأسرية/مدونة الأسرة.json` — **399 articles** (المادة 1 → المادة 400, sans المادة 139),
JSON valide, zéro référence dupliquée, zéro champ manquant. **L'écart avec les 1 506 articles
annoncés dans le cahier technique est majeur (399 ≠ 1 506)** : le chiffre du cahier des charges
doit être rectifié ou sa source documentée (le Code de la famille marocain de 2004 comporte
officiellement 400 articles, ce qui correspond aux données réelles : 399 records + المادة 139
absente du fichier). À faire valider par l'encadrante.

## 2. Répartition par domaine

| Domaine | Fichiers | Valides | Lois (fichiers) | Articles loi | Records FaQ |
|---|---|---|---|---|---|
| FaQ | 5 | 5 | 5 | 0 | 2840 |
| المادة المدنية | 8 | 8 | 8 | 2036 | — |
| المادة التجارية | 9 | 9 | 9 | 1724 | — |
| المهن القانونية والقضائية | 40 | 39 | 40 | 1525 | — |
| المادة الإدارية | 12 | 12 | 12 | 1204 | — |
| القوانين التنظيمية | 15 | 15 | 15 | 1197 | — |
| (racine) | 4 | 4 | 4 | 1013 | — |
| النصوص المنظمة للسير | 22 | 22 | 22 | 970 | — |
| المادة الاجتماعية | 17 | 12 | 17 | 857 | — |
| القانون الجنائي | 1 | 1 | 1 | 717 | — |
| المادة العقارية | 5 | 5 | 5 | 656 | — |
| السلطة القضائية | 21 | 21 | 21 | 638 | — |
| المادة الأسرية | 11 | 11 | 11 | 555 | — |
| النصوص المتعلقة بالماء | 26 | 26 | 26 | 534 | — |
| المعهد العالي للقضاء | 7 | 7 | 7 | 321 | — |
| التنظيم القضائي | 7 | 7 | 7 | 290 | — |
| دستور المملكة المغربية 2011 | 1 | 1 | 1 | 180 | — |

Top 5 des fichiers les plus volumineux :

| Fichier | Taille | Records |
|---|---|---|
| `FaQ/faq_data.json` | 743 750 o | 1 677 (FaQ) |
| `(racine)/tmpB118.json` | 669 148 o | 914 |
| `المادة المدنية/قانون الالتزامات والعقود.json` | 590 495 o | 1 315 |
| `القانون الجنائي/القانون الجنائي.json` | 488 718 o | 717 |
| `المادة التجارية/مدونة التجارة.json` | 463 864 o | 800 |

## 3. Structure JSON réelle

### 3.1 Fichiers de lois (hors FaQ)

- **100 % des fichiers de lois valides** sont des listes JSON d'objets : `[{reference, contenu}, …]`.
- Conforme au Data Schema annoncé (`reference` / `contenu`).

### 3.2 Fichiers FaQ — structure DIFFÉRENTE

| Clés | Records |
|---|---|
| `categorie, question, reponse, source` | 2 754 |
| `question, reponse, source` | 45 |
| `categorie, question, reponse` | 41 |

Les 2 840 records FaQ sont des **questions-réponses administratives** (CIN, CNSS, passeport,
vignette, tribunaux), en arabe dialectal et français. **Ce ne sont pas des articles de loi** :
ils ne doivent pas suivre le même pipeline d'ingestion ni prétendre au statut de « source ».

### 3.3 Anomalie de clé dans 5 records de loi

5 enregistrements utilisent la clé **`contenو`** (faute de frappe, و arabe au lieu de `u`)
au lieu de `contenu` → ces articles sont **invisibles** pour un lecteur strict du schéma :

| Fichier | Index | Référence |
|---|---|---|
| `(racine)/tmpB118.json` | 880 | الفصل 737-1 |
| `(racine)/tmpB118.json` | 907 | الفصل 750 |
| `السلطة القضائية/القانون التنظيمي رقم.13 100.json` | 97 | المادة 98 |
| `السلطة القضائية/القانون التنظيمي رقم.13 100.json` | 117 | المادة 117 |
| `السلطة القضائية/قرار الرئيس المنتدب…رقم 16 23 رقم 10.json` | 47 | المادة 48 |

## 4. Qualité des champs `reference` / `contenu` (hors FaQ)

| Contrôle | Résultat |
|---|---|
| Articles avec `reference` + `contenu` valides | **14412** |
| Articles sans `reference` | **0** |
| Articles sans `contenu` (clé absente — dont 5 clé `contenو`) | **5** |
| Articles avec `contenu` vide/blanc | **0** |
| Articles dont `contenu` ne contient pas de script arabe | **0** |
| Enregistrements non-dictionnaires | **0** |

### 4.1 Distribution des formats de `reference`

| Format | Nombre | Exemple |
|---|---|---|
| المادة N (numérique) | 10489 | المادة 5 |
| الفصل N (chapitre/section) | 3346 | الفصل 737 |
| المادة + littéral (الأولى…) | 236 | المادة الأولى |
| المادة N (numérique) avec suffixe -k | 166 | المادة 47-2 |
| المادة + texte additionnel (تتمة…) | 114 | المادة 49 (تتمة) |
| البند N (alinéa) | 39 | البند 3 من الجدول |
| autre | 22 | — |

**Conséquence** : `reference` n'est pas un champ normalisé. Une normalisation est requise
(`article_number` numérique + `reference` d'affichage) avant toute indexation fiable.

## 5. Préservation du texte arabe

- Décodage **utf-8-sig** réussi sur 100 % des fichiers non vides → encodage propre.
- **0 signature de mojibake** détectée (aucun `Ø§`, `Ù…` caractéristique d'un double encodage).
- Noms de dossiers et fichiers arabes intacts dans le ZIP.
- 0 article(s) de loi sans caractère arabe dans `contenu`
  (à contrôler : potentiellement des contenus FR ou des résidus de scraping).
- Le FaQ mélange arabe dialectal et français — prévu, cohérent avec le besoin bilingue.

## 6. Doublons et fichiers problématiques

### 6.1 Fichiers vides (0 octet) — 6

- `المادة الاجتماعية/مرسوم بتحديد مبلغ الحد الأدنى القانوني للأجر في الصناعة والتجارة والمهن الحرة الفلاحية.json`
- `المادة الاجتماعية/مرسوم بتحديد مبلغ الحد الأدنى القانوني للأجر في النشاطات الفلاحية وغير الفلاحية.json`
- `المادة الاجتماعية/مرسوم بتطبيق أحكام القانون رقم 45.18 المتعلق بتنظيم مهنة العاملات والعاملين الاجتماعين.json`
- `المادة الاجتماعية/مرسوم برفع مبالغ الإيرادات الممنوحة للمصابين بحوادث الشغل والأمراض المهنية أو لذوي حقوقهم.json`
- `المادة الاجتماعية/مرسوم رقم 2.10.319 بشأن التعريفة المطبقة على تأسيس الإيرادات الممنوحة تعويضا عن حوادث الشغل.json`
- `المهن القانونية والقضائية/مرسوم بتفويض السلطة إلى وزير العدل لتحديد تعريفات عقود المفوضين القضائيين وعقود الموثقين العبرية.json`

### 6.2 Fichiers temporaires `tmp*.json` — 25 (nom NON significatif)

Pour ces 25 fichiers, **la loi ne peut pas être déduite du nom** (contre la convention
`domaine = dossier`, `loi = nom de fichier`). Répartition :

- `التنظيم القضائي` : 7
- `السلطة القضائية` : 7
- `(racine)` : 4
- `المادة التجارية` : 3
- `القوانين التنظيمية` : 1
- `المهن القانونية والقضائية` : 1
- `النصوص المتعلقة بالماء` : 1
- `النصوص المنظمة للسير` : 1

### 6.3 Lois présentes dans plusieurs dossiers — 7 noms

| Nom de loi | Dossiers | Contenu |
|---|---|---|
| tmp77AA | (racine) / السلطة القضائية | DIFFÉRENT (2 versions !) |
| tmp9286 | (racine) / السلطة القضائية | DIFFÉRENT (2 versions !) |
| tmp9F69 | (racine) / السلطة القضائية | DIFFÉRENT (2 versions !) |
| القانون التنظيمي رقم 111.14 المتعلق بالجهات | القوانين التنظيمية / المادة الإدارية | DIFFÉRENT (2 versions !) |
| القانون التنظيمي رقم 112.14 المتعلق بالعمالات والأقاليم | القوانين التنظيمية / المادة الإدارية | DIFFÉRENT (2 versions !) |
| القانون التنظيمي رقم 113.14 المتعلق بالجماعات | القوانين التنظيمية / المادة الإدارية | DIFFÉRENT (2 versions !) |
| القانون رقم 67.12 المتعلق بتنظيم العلاقات التعاقدية بين المكري والمكتري للمحلات المعدة للسكنى أو للاستعمال المهني | المادة التجارية / المادة المدنية | DIFFÉRENT (2 versions !) |

**Point critique** : les lois organiques 111.14 / 112.14 / 113.14 existent en **deux versions
différentes** (tailles et empreintes distinctes) selon le dossier → risque de citation
contradictoire. Décision de version requise avant ingestion.

### 6.4 Doublons exacts (SHA-256 identique) — 3 groupes

- `المادة الإدارية/الميثاق الوطني للاتمركز الإداري.json` | `المادة الإدارية/تبسيط المساطر والإجراءات الإدارية.json`
- `المهن القانونية والقضائية/قرار لوزير العدل رقم 980.09 بتحديد معايير انتقال العدول.json` | `المهن القانونية والقضائية/قرار مشترك لوزير العدل والحريات ووزير الاقتصاد والمالية رقم   2444.12.json`
- `النصوص المتعلقة بالماء/مرسوم رقم 2.97.414 يتعلق بكيفيات تحديد وتحصيل الإتاوة عن استعمال مياه الملك العام المائي.json` | `النصوص المتعلقة بالماء/مرسوم يتعلق بالمخطط الوطني للماء والمخطط التوجيهي للتهيئة المندمجة لموارد المياه والمخطط المحلي لتدبير المياه.json`

### 6.5 Références dupliquées intra-fichier — 1

- `المادة المدنية/قانون الالتزامات والعقود.json` : `الفصل 987` × 2

### 6.6 Autres anomalies de parsing/structure — 6 entrées

| Domaine | Fichier | Problème |
|---|---|---|
| المادة الاجتماعية | مرسوم بتحديد مبلغ الحد الأدنى القانوني للأجر في الصناعة والتجارة والمهن الحرة الفلاحية.json | EMPTY_FILE |
| المادة الاجتماعية | مرسوم بتحديد مبلغ الحد الأدنى القانوني للأجر في النشاطات الفلاحية وغير الفلاحية.json | EMPTY_FILE |
| المادة الاجتماعية | مرسوم بتطبيق أحكام القانون رقم 45.18 المتعلق بتنظيم مهنة العاملات والعاملين الاجتماعين.json | EMPTY_FILE |
| المادة الاجتماعية | مرسوم برفع مبالغ الإيرادات الممنوحة للمصابين بحوادث الشغل والأمراض المهنية أو لذوي حقوقهم.json | EMPTY_FILE |
| المادة الاجتماعية | مرسوم رقم 2.10.319 بشأن التعريفة المطبقة على تأسيس الإيرادات الممنوحة تعويضا عن حوادث الشغل.json | EMPTY_FILE |
| المهن القانونية والقضائية | مرسوم بتفويض السلطة إلى وزير العدل لتحديد تعريفات عقود المفوضين القضائيين وعقود الموثقين العبرية.json | EMPTY_FILE |

## 7. Impacts sur le Data Schema v1.0 — recommandations

1. **`document_id` obligatoire** : déduit du nom de fichier pour les 186 fichiers nommés,
   mais **impossible pour les 25 `tmp*.json`** → mapping manuel requis (identifier la loi réelle)
   ou exclusion temporaire documentée.
2. **Champs à ajouter** : `domain` (dossier), `law_name` (nom de fichier), `language` (`ar`/`fr`),
   `article_number` (numérique normalisé), `version`, `date_effect`, `source_url`, `ingested_at`,
   `file_hash` (§9.3 du cahier des charges global).
3. **Normalisation des références** : gérer `المادة الأولى`/`المادة 2`/`المادة 47-2`/`الفصل N`/
   `البند N`/`المادة 49 (تتمة)` — types d'unité distincts (article, chapitre, alinéa, suite).
4. **Déduplication** : 3 doublons exacts à éliminer ; 3 lois en double **versionné** à arbitrer.
5. **Correction `contenو`** : 5 articles à réparer (clé → `contenu`) — correction de données,
   à valider avant ingestion (l'audit ne modifie rien).
6. **FaQ hors schéma lois** : pipeline séparé (ou exclusion de la v1) — ne pas ingérer comme
   des articles citables.
7. **Moudawana identifiée** : `المادة الأسرية/مدونة الأسرة.json` — 399 articles (1→400, المادة 139
   absente), fichier valide et propre. Écart majeur avec les 1 506 articles annoncés dans le
   cahier technique → chiffre à rectifier avec l'encadrante ; « المادة 139 » à rechercher
   (absence réelle dans la loi ou record perdu lors de la collecte ?).

## 8. Vérification ciblée — Moudawana (`مدونة الأسرة.json`)

*Vérification demandée le 17/11/2026 après identification du fichier par l'équipe.*

| Contrôle | Résultat |
|---|---|
| Localisation | `المادة الأسرية/مدونة الأسرة.json` (153 213 octets, unique dans le corpus) |
| JSON valide | **Oui** — liste de 399 objets |
| Clés des records | 100 % `{reference, contenu}` — aucune variante |
| `reference` manquante | **0** |
| `contenu` manquant / vide | **0** / **0** |
| Références dupliquées | **0** |
| Format des références | 100 % `المادة N` (numérique standard) |
| Script arabe dans `contenu` | 100 % des records |
| Couverture numérique | المادة 1 → المادة 400, **المادة 139 absente** |
| **Total réel** | **399 articles** vs **1 506 annoncés** dans le cahier technique → écart à faire valider |

Premier record : `المادة 1` — « يطلق على هذا القانون اسم مدونة الأسرة… » (désignation de la loi).
Dernier record : `المادة 400` — renvoi au rite malékite (article final typique de la Moudawana).

## 9. Méthodologie

- Copie extraite vers un dossier temporaire d'audit ; ZIP source intact.
- Parcours récursif `rglob('*.json')`, décodage utf-8-sig, analyse structurelle + contenus.
- Empreintes SHA-256 pour la détection de doublons exacts.
- Aucune écriture dans le corpus ; rapport généré à la racine du dépôt projet.
