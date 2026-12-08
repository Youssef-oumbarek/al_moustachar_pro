from unittest.mock import MagicMock, patch

from scripts import ingest_legal_article_49_16_33 as ingest_article


def _record():
    return {
        "_id": "article-49-16-33",
        "law_name": "Loi 49.16",
        "domain_name_ar": "المادة التجارية",
        "article_number": "33",
        "reference_original": "Article 33",
        "source_contenu": "Texte officiel de test.",
    }


def test_targeted_article_ingestion_inserts_only_article_33():
    pipeline = MagicMock()
    pipeline.scan_corpus.return_value = ([_record()], [])
    pipeline.build_vectorize_text.side_effect = lambda text: text[:480]
    collection = MagicMock()
    collection.find.side_effect = [[], [{
        "_id": "article-49-16-33", "article_number": "33"
    }]]
    pipeline.adapter.get_collection.return_value = collection

    with patch.object(ingest_article, "IngestionPipeline", return_value=pipeline):
        ingest_article.main()

    collection.insert_one.assert_called_once()
    inserted = collection.insert_one.call_args.args[0]
    assert inserted["_id"] == "article-49-16-33"
    assert inserted["$vectorize"] == "Loi 49.16 - Article 33\nTexte officiel de test."


def test_targeted_article_ingestion_skips_existing_article():
    pipeline = MagicMock()
    pipeline.scan_corpus.return_value = ([_record()], [])
    collection = MagicMock()
    collection.find.return_value = [{
        "_id": "article-49-16-33", "law_name": "Loi 49.16"
    }]
    pipeline.adapter.get_collection.return_value = collection

    with patch.object(ingest_article, "IngestionPipeline", return_value=pipeline):
        ingest_article.main()

    collection.insert_one.assert_not_called()
