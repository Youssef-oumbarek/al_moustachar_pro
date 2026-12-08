"""Insert the verified Loi 49-16 Article 33 into the configured Astra corpus.

This is a targeted operation: it inserts only the Article 33 record from the
local official corpus file and skips it when its deterministic ID is present.
Run explicitly with the project virtual environment after reviewing the target.
"""

from __future__ import annotations

import logging

from orchestration.adapters.astra_client import COLL_LEGAL_ARTICLES
from scripts.ingest_corpus import IngestionPipeline


def main() -> None:
    logging.basicConfig(level=logging.WARNING)
    logging.getLogger("astrapy").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    pipeline = IngestionPipeline()
    law_records, _ = pipeline.scan_corpus()
    candidates = [
        record
        for record in law_records
        if "49.16" in record.get("law_name", "").replace("-", ".")
        and record.get("article_number") == "33"
    ]
    if len(candidates) != 1:
        raise RuntimeError(
            f"Expected exactly one local Loi 49-16 Article 33 record; found {len(candidates)}."
        )

    record = candidates[0]
    collection = pipeline.adapter.get_collection(COLL_LEGAL_ARTICLES)
    existing = list(collection.find(
        {
            "article_number": "33",
            "domain_name_ar": record["domain_name_ar"],
        },
        projection={"_id": 1, "law_name": 1},
        limit=1000,
    ))
    article_exists = any(
        "49.16" in str(item.get("law_name", "")).replace("-", ".")
        for item in existing
    )
    if article_exists:
        print("Article 33 is already present in the configured legal collection.")
        return

    vector_text = (
        f"{record['law_name']} - {record['reference_original']}\n"
        f"{record['source_contenu']}"
    )
    record["$vectorize"] = pipeline.build_vectorize_text(vector_text)
    try:
        collection.insert_one(record)
    except Exception as exc:
        # Avoid logging provider response bodies or request headers.
        raise RuntimeError(
            f"Article 33 insertion failed ({exc.__class__.__name__})."
        ) from None

    verified = list(
        collection.find(
            {"_id": record["_id"]},
            projection={"_id": 1, "law_name": 1, "article_number": 1, "source_contenu": 1},
            limit=1,
        )
    )
    if not verified or verified[0].get("article_number") != "33":
        raise RuntimeError("Article 33 insert did not become visible in Astra DB.")
    print("Inserted and verified Loi 49-16 Article 33 in the legal collection.")


if __name__ == "__main__":
    main()
