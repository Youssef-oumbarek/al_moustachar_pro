"""Resumable Astra Vectorize ingestion pipeline for AL-MOUSTACHAR.

Processes the Moroccan legal corpus (laws & FAQ), extracts metadata, normalizes
schema anomalies non-destructively and upserts records into Astra DB collections
that compute embeddings server-side (`$vectorize`).

No client-side embedding is generated: the target collections are created with an
Astra Vectorize service (see ``AstraDBAdapter.init_collections``), so the provider
configured through ``ASTRA_VECTORIZE_PROVIDER`` / ``ASTRA_VECTORIZE_MODEL`` embeds
each stored text. OpenRouter is therefore only used for answer generation.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
from typing import Any, Dict, List, Optional, Set, Tuple

from dotenv import load_dotenv

from orchestration.adapters.astra_client import (
    COLL_FAQ_ENTRIES,
    COLL_LEGAL_ARTICLES,
    COLL_LEGAL_DOCUMENTS,
    AstraDBAdapter,
)

load_dotenv()

DEFAULT_CORPUS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data",
    "corpus",
    "data loi maroc",
)

# NVIDIA NV-Embed-QA (Astra Vectorize default) rejects inputs longer than 512
# tokens. Arabic tokenizes at roughly 1.2-1.3 tokens per character, so a 480
# character budget keeps the worst case safely under the limit. The full article
# body remains stored in ``source_contenu`` for answer generation.
MAX_VECTORIZE_CHARS = 480

# Astra DB rejects indexed string values larger than 8000 bytes. Very long
# articles/FAQ answers are truncated just below that limit (the original source
# file remains the system of record) instead of failing the whole ingestion.
MAX_INDEXED_STRING_BYTES = 7900


def compute_file_sha256(filepath: str) -> str:
    """Compute SHA-256 hash of a file."""
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def compute_doc_id(source_path: str, reference: str) -> str:
    """Deterministic document identifier for idempotency."""
    key = f"{source_path}::{reference.strip()}".encode("utf-8")
    return f"art_{hashlib.md5(key).hexdigest()}"


def parse_article_number(reference: str) -> Optional[str]:
    """Extract numeric or ordinal article reference."""
    match = re.search(r"\d+", reference)
    if match:
        return match.group(0)
    return None


class IngestionPipeline:
    """Orchestrates reading, cleaning, vectorizing and storing corpus records."""

    def __init__(
        self,
        corpus_dir: str = DEFAULT_CORPUS_DIR,
        batch_size: int = 50,
    ):
        self.corpus_dir = corpus_dir
        self.batch_size = batch_size
        self.adapter = AstraDBAdapter()

        self.stats = {
            "total_files_scanned": 0,
            "law_files": 0,
            "faq_files": 0,
            "empty_files": [],
            "law_articles_processed": 0,
            "faq_records_processed": 0,
            "typo_corrections_contenw": 0,
            "articles_already_existing": 0,
            "articles_upserted": 0,
            "faq_already_existing": 0,
            "faq_upserted": 0,
            "errors": [],
        }

    @staticmethod
    def build_vectorize_text(text: str) -> str:
        """Return the text Astra Vectorize should embed.

        Astra rejects empty strings for ``$vectorize``, so blank documents fall
        back to a neutral placeholder. Long texts are truncated to respect the
        provider's 512-token input limit; the uncompromised article body stays
        in ``source_contenu`` for answer generation.
        """
        cleaned = text.strip() if text else ""
        if not cleaned:
            return "[Texte vide]"
        return cleaned[:MAX_VECTORIZE_CHARS]

    @staticmethod
    def _truncate_utf8(text: str, max_bytes: int) -> str:
        """Truncate a string to at most ``max_bytes`` UTF-8 bytes, safely."""
        encoded = text.encode("utf-8")
        if len(encoded) <= max_bytes:
            return text
        return encoded[:max_bytes].decode("utf-8", errors="ignore")

    def prepare_document(self, doc: Dict[str, Any]) -> Dict[str, Any]:
        """Trim fields that would violate Astra's indexed-string size limit."""
        prepared = dict(doc)
        for field in ("source_contenu", "reponse"):
            value = prepared.get(field)
            if not isinstance(value, str):
                continue
            truncated = self._truncate_utf8(value, MAX_INDEXED_STRING_BYTES)
            if truncated != value:
                prepared[field] = truncated
                prepared["content_truncated"] = True
        return prepared

    def _insert_batch(
        self,
        coll: Any,
        docs: List[Dict[str, Any]],
        kind: str,
        offset: int,
    ) -> int:
        """Insert a batch, falling back to per-document inserts on failure.

        A single oversized or malformed document must not discard the 49 valid
        documents that share its batch.
        """
        try:
            coll.insert_many(docs, ordered=False)
            return len(docs)
        except Exception as exc:
            self.stats["errors"].append(
                f"Batch {kind} insert error at index {offset}: {exc}"
            )
            print(f" ! Batch {kind} failed at index {offset}, retrying individually: {exc}")

        inserted = 0
        for idx, doc in enumerate(docs):
            try:
                coll.insert_one(doc)
                inserted += 1
            except Exception as exc:
                message = str(exc)
                if "DOCUMENT_ALREADY_EXISTS" in message or "already exists" in message:
                    # The batch inserted this document before failing on another one.
                    continue
                self.stats["errors"].append(
                    f"Item {kind} insert error at index {offset + idx}: {exc}"
                )
        return inserted

    def scan_corpus(self) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """Scan directory, classify files and extract raw records with metadata."""
        law_records = []
        faq_records = []

        if not os.path.exists(self.corpus_dir):
            raise FileNotFoundError(f"Corpus directory not found: {self.corpus_dir}")

        for root, _, files in os.walk(self.corpus_dir):
            for file in files:
                if not file.endswith(".json"):
                    continue

                self.stats["total_files_scanned"] += 1
                full_path = os.path.join(root, file)
                rel_path = os.path.relpath(full_path, self.corpus_dir)
                file_sha256 = compute_file_sha256(full_path)

                if os.path.getsize(full_path) == 0:
                    self.stats["empty_files"].append(rel_path)
                    continue

                try:
                    with open(full_path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                except Exception as exc:
                    self.stats["errors"].append(f"JSON decode error in {rel_path}: {exc}")
                    continue

                is_faq = "faq" in file.lower() or "faq" in rel_path.lower()

                if is_faq and isinstance(data, list):
                    self.stats["faq_files"] += 1
                    for item in data:
                        if isinstance(item, dict):
                            self.stats["faq_records_processed"] += 1
                            q = item.get("question", "").strip()
                            r = item.get("reponse", "").strip()
                            faq_records.append({
                                "_id": f"faq_{hashlib.md5((q + r).encode()).hexdigest()}",
                                "categorie": item.get("categorie", "Général"),
                                "question": q,
                                "reponse": r,
                                "source": item.get("source", "Portail officiel"),
                                "source_file": rel_path,
                            })
                elif isinstance(data, list):
                    self.stats["law_files"] += 1
                    domain = os.path.basename(root) if root != self.corpus_dir else "Général"
                    law_name = os.path.splitext(file)[0]
                    is_tmp = file.startswith("tmp")

                    for item in data:
                        if not isinstance(item, dict):
                            continue

                        contenu = item.get("contenu")
                        if contenu is None and "conten\u0648" in item:
                            contenu = item.get("conten\u0648")
                            self.stats["typo_corrections_contenw"] += 1

                        reference = item.get("reference", "").strip()
                        if not reference and not contenu:
                            continue

                        self.stats["law_articles_processed"] += 1
                        doc_id = compute_doc_id(rel_path, reference)
                        art_num = parse_article_number(reference)

                        law_records.append({
                            "_id": doc_id,
                            "domain_name_ar": domain,
                            "law_name": law_name,
                            "is_temporary_file": is_tmp,
                            "reference_original": reference,
                            "article_number": art_num,
                            "source_contenu": contenu or "",
                            "source_file": rel_path,
                            "source_file_sha256": file_sha256,
                            "language": "ar" if re.search(r"[\u0600-\u06FF]", reference + (contenu or "")) else "fr",
                        })

        return law_records, faq_records

    def get_existing_ids(self, collection_name: str) -> Set[str]:
        """Fetch all existing document IDs from an Astra DB collection for resuming."""
        print(f"Fetching existing IDs from collection '{collection_name}'...")
        coll = self.adapter.get_collection(collection_name)
        existing = set()
        try:
            for doc in coll.find({}, projection={"_id": 1}):
                existing.add(doc["_id"])
        except Exception as e:
            print(f"Could not fetch existing IDs ({e}), proceeding with full set.")
        print(f"Found {len(existing)} existing records in '{collection_name}'.")
        return existing

    def ingest_records(
        self,
        law_records: List[Dict[str, Any]],
        faq_records: List[Dict[str, Any]],
        max_laws: Optional[int] = None,
        max_faq: Optional[int] = None,
    ):
        """Upsert records into Astra DB with server-side Vectorize embeddings.

        Each document stores its source text in ``$vectorize`` so Astra computes
        and indexes the embedding. Existing ``_id`` values are skipped to keep the
        run resumable.
        """
        # Ensure the Vectorize collections exist before any insert.
        for coll_name in (COLL_LEGAL_ARTICLES, COLL_FAQ_ENTRIES):
            created = self.adapter.ensure_vectorize_collection(coll_name)
            print(
                f"Collection '{coll_name}': "
                f"{'created (Astra Vectorize)' if created else 'already exists'}"
            )

        articles_coll = self.adapter.get_collection(COLL_LEGAL_ARTICLES)
        faq_coll = self.adapter.get_collection(COLL_FAQ_ENTRIES)

        target_laws = law_records[:max_laws] if max_laws else law_records
        target_faq = faq_records[:max_faq] if max_faq else faq_records

        # 1. Check existing law articles to avoid re-embedding
        existing_law_ids = self.get_existing_ids(COLL_LEGAL_ARTICLES)
        pending_laws = [d for d in target_laws if d["_id"] not in existing_law_ids]
        self.stats["articles_already_existing"] = len(target_laws) - len(pending_laws)

        print(f"\nTotal laws to ingest: {len(target_laws)} ({self.stats['articles_already_existing']} already in DB, {len(pending_laws)} pending)")

        start_time = time.time()
        for i in range(0, len(pending_laws), self.batch_size):
            batch = pending_laws[i : i + self.batch_size]

            try:
                docs_to_insert = []
                for raw_doc in batch:
                    doc = self.prepare_document(raw_doc)
                    text = (
                        f"{doc['law_name']} - {doc['reference_original']}\n"
                        f"{doc['source_contenu']}"
                    )
                    doc["$vectorize"] = self.build_vectorize_text(text)
                    docs_to_insert.append(doc)

                inserted = self._insert_batch(
                    articles_coll, docs_to_insert, "law", i
                )
                self.stats["articles_upserted"] += inserted

                elapsed = time.time() - start_time
                total_done = self.stats["articles_already_existing"] + self.stats["articles_upserted"]
                pct = (total_done / len(target_laws)) * 100
                print(f" [Laws {pct:.1f}%] Batch {i//self.batch_size + 1}: {inserted} docs inserted. (Total: {total_done}/{len(target_laws)}) [{elapsed:.1f}s]")
            except Exception as e:
                self.stats["errors"].append(f"Batch law insert error at index {i}: {e}")
                print(f" ! Warning on batch {i}: {e}")

            time.sleep(0.1)

        # 2. Check existing FAQ records
        existing_faq_ids = self.get_existing_ids(COLL_FAQ_ENTRIES)
        pending_faq = [d for d in target_faq if d["_id"] not in existing_faq_ids]
        self.stats["faq_already_existing"] = len(target_faq) - len(pending_faq)

        print(f"\nTotal FAQs to ingest: {len(target_faq)} ({self.stats['faq_already_existing']} already in DB, {len(pending_faq)} pending)")

        for i in range(0, len(pending_faq), self.batch_size):
            batch = pending_faq[i : i + self.batch_size]

            try:
                docs_to_insert = []
                for raw_doc in batch:
                    doc = self.prepare_document(raw_doc)
                    text = f"{doc['categorie']} : {doc['question']}\n{doc['reponse']}"
                    doc["$vectorize"] = self.build_vectorize_text(text)
                    docs_to_insert.append(doc)

                inserted = self._insert_batch(faq_coll, docs_to_insert, "faq", i)
                self.stats["faq_upserted"] += inserted

                elapsed = time.time() - start_time
                total_done = self.stats["faq_already_existing"] + self.stats["faq_upserted"]
                pct = (total_done / len(target_faq)) * 100
                print(f" [FAQs {pct:.1f}%] Batch {i//self.batch_size + 1}: {inserted} docs inserted. (Total: {total_done}/{len(target_faq)}) [{elapsed:.1f}s]")
            except Exception as e:
                self.stats["errors"].append(f"Batch FAQ insert error at index {i}: {e}")
                print(f" ! Warning on FAQ batch {i}: {e}")

            time.sleep(0.1)

        # Write audit event in Astra DB
        try:
            self.adapter.log_audit_event(
                "CORPUS_INGESTION_COMPLETED",
                {
                    "articles_upserted": self.stats["articles_upserted"],
                    "articles_existing": self.stats["articles_already_existing"],
                    "faq_upserted": self.stats["faq_upserted"],
                    "faq_existing": self.stats["faq_already_existing"],
                    "errors_count": len(self.stats["errors"]),
                    "duration_seconds": round(time.time() - start_time, 2),
                },
            )
        except Exception:
            pass


def main():
    # The corpus contains Arabic text; make Windows consoles UTF-8 safe.
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

    parser = argparse.ArgumentParser(description="Ingest legal corpus into Astra DB via Vectorize.")
    parser.add_argument("--limit-laws", type=int, default=None, help="Limit number of laws to ingest.")
    parser.add_argument("--limit-faq", type=int, default=None, help="Limit number of FAQs to ingest.")
    parser.add_argument("--scan-only", action="store_true", help="Only scan and report without writing to DB.")
    args = parser.parse_args()

    pipeline = IngestionPipeline()
    print("=== AL-MOUSTACHAR Ingestion Pipeline (Astra Vectorize) ===")
    laws, faqs = pipeline.scan_corpus()
    print(f"Files scanned: {pipeline.stats['total_files_scanned']}")
    print(f"Law articles found: {len(laws)}")
    print(f"FAQ records found: {len(faqs)}")
    print(f"Anomalies (contenu typo corrected): {pipeline.stats['typo_corrections_contenw']}")
    print(f"Empty files skipped: {len(pipeline.stats['empty_files'])}")

    if args.scan_only:
        print("\nScan-only mode: Exiting without DB upsert.")
        return

    pipeline.ingest_records(laws, faqs, max_laws=args.limit_laws, max_faq=args.limit_faq)

    report_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "docs",
        "INGESTION_EXECUTION_REPORT.json",
    )
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(pipeline.stats, f, indent=2, ensure_ascii=False)

    print("\n=== Ingestion Finished ===")
    print(f"Articles in DB (new + pre-existing): {pipeline.stats['articles_upserted'] + pipeline.stats['articles_already_existing']}")
    print(f"FAQ in DB (new + pre-existing): {pipeline.stats['faq_upserted'] + pipeline.stats['faq_already_existing']}")
    print(f"Errors: {len(pipeline.stats['errors'])}")
    print(f"Execution report written to: {report_path}")


if __name__ == "__main__":
    main()
