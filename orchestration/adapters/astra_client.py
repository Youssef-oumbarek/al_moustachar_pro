"""DataStax Astra DB Adapter for AL-MOUSTACHAR.

Handles connection, collection management, vector search, and document persistence
using the official DataStax AstraPy library (Data API).
"""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional
from dotenv import load_dotenv

from astrapy import DataAPIClient
from astrapy.constants import VectorMetric
from astrapy.info import (
    CollectionDefinition,
    CollectionVectorOptions,
    VectorServiceOptions,
)

from backend.config import settings

# Load .env variables
load_dotenv()

# Legacy client-side embedding configuration (kept for rollback/reference).
DEFAULT_VECTOR_DIMENSION = 1536
DEFAULT_VECTOR_METRIC = VectorMetric.COSINE

# Vectorize collections take longer to provision than plain collections, so the
# control-plane call needs a more generous timeout than the astrapy default.
COLLECTION_ADMIN_TIMEOUT_MS = 120_000


def _safe_vectorize_error_reason(exc: Exception) -> str:
    """Summarize Astra failures without logging response bodies or credentials."""
    response = getattr(exc, "response", None)
    status = (
        getattr(exc, "status_code", None)
        or getattr(response, "status_code", None)
        or getattr(exc, "http_status", None)
    )
    if isinstance(status, int):
        reason = {
            400: "invalid vector search request or collection configuration",
            401: "Astra authentication rejected",
            403: "Astra permission denied",
            404: "collection or Vectorize resource not found",
            408: "Astra request timed out",
            429: "Astra rate limit reached",
            500: "Astra internal error",
            502: "Astra gateway error",
            503: "Astra temporarily unavailable",
            504: "Astra gateway timed out",
        }.get(status, "Astra returned an HTTP error")
        return f"HTTP {status} ({reason})"
    name = type(exc).__name__
    if "timeout" in name.lower():
        return f"{name} (Astra request timed out)"
    if "connection" in name.lower() or "network" in name.lower():
        return f"{name} (Astra connection/network failure)"
    return f"{name} (Astra Vectorize request failed)"

# Dedicated Vectorize collections. They are intentionally different from the
# legacy `legal_articles` / `faq_entries` collections so a migration never
# mutates or mixes vectors produced by two different embedding models.
COLL_LEGAL_ARTICLES = settings.ASTRA_LEGAL_COLLECTION
COLL_FAQ_ENTRIES = settings.ASTRA_FAQ_COLLECTION
COLL_LEGAL_DOCUMENTS = "legal_documents"
COLL_CHAT_SESSIONS = "chat_sessions"
COLL_CHAT_MESSAGES = "chat_messages"
COLL_HITL_REVIEWS = "hitl_reviews"
COLL_AUDIT_LOGS = "audit_logs"

# Legacy collection names (read-only reference / rollback).
LEGACY_LEGAL_ARTICLES = "legal_articles"
LEGACY_FAQ_ENTRIES = "faq_entries"


class AstraVectorizeError(RuntimeError):
    """Raised when an Astra Vectorize collection operation fails."""


class AstraDBAdapter:
    """Encapsulates all Astra DB Data API interactions."""

    def __init__(
        self,
        api_endpoint: Optional[str] = None,
        application_token: Optional[str] = None,
        keyspace: Optional[str] = None,
    ):
        self.api_endpoint = api_endpoint or os.environ.get("ASTRA_DB_API_ENDPOINT")
        self.application_token = application_token or os.environ.get("ASTRA_DB_APPLICATION_TOKEN")
        self.keyspace = keyspace or os.environ.get("ASTRA_DB_KEYSPACE")

        if not self.api_endpoint or not self.application_token:
            raise ValueError(
                "Astra DB credentials missing: ASTRA_DB_API_ENDPOINT and "
                "ASTRA_DB_APPLICATION_TOKEN must be set in environment or passed to constructor."
            )

        self.client = DataAPIClient(self.application_token)
        self.db = (
            self.client.get_database(self.api_endpoint, keyspace=self.keyspace)
            if self.keyspace
            else self.client.get_database(self.api_endpoint)
        )

    def ping(self) -> Dict[str, Any]:
        """Test database connectivity and list existing collections."""
        collection_names = self.db.list_collection_names()
        return {
            "status": "connected",
            "keyspace": self.keyspace or "default",
            "collections": collection_names,
        }

    @staticmethod
    def _vectorize_service_options() -> VectorServiceOptions:
        """Build the Astra Vectorize service descriptor from settings."""
        return VectorServiceOptions(
            provider=settings.ASTRA_VECTORIZE_PROVIDER,
            model_name=settings.ASTRA_VECTORIZE_MODEL,
        )

    @classmethod
    def _vectorize_collection_definition(cls) -> CollectionDefinition:
        """Collection definition with server-side embeddings (``$vectorize``)."""
        return CollectionDefinition(
            vector=CollectionVectorOptions(
                metric=DEFAULT_VECTOR_METRIC,
                service=cls._vectorize_service_options(),
            )
        )

    @staticmethod
    def _legacy_vector_collection_definition(
        vector_dimension: int = DEFAULT_VECTOR_DIMENSION,
    ) -> CollectionDefinition:
        return CollectionDefinition(
            vector=CollectionVectorOptions(
                dimension=vector_dimension,
                metric=DEFAULT_VECTOR_METRIC,
            )
        )

    def init_collections(
        self,
        vector_dimension: int = DEFAULT_VECTOR_DIMENSION,
        *,
        vectorize: bool = True,
    ) -> Dict[str, str]:
        """Initialize all required vector and standard document collections.

        By default the legal/FAQ collections use Astra Vectorize (server-side
        embeddings computed by the configured provider). Pass ``vectorize=False``
        to create legacy client-side vector collections with an explicit
        dimension instead.

        Idempotent: checks for collection existence before creating.
        """
        existing = set(self.db.list_collection_names())
        results: Dict[str, str] = {}

        vector_def = (
            self._vectorize_collection_definition()
            if vectorize
            else self._legacy_vector_collection_definition(vector_dimension)
        )
        vector_label = "vectorize" if vectorize else "vector"

        for coll_name in (COLL_LEGAL_ARTICLES, COLL_FAQ_ENTRIES):
            if coll_name not in existing:
                self.db.create_collection(
                    coll_name,
                    definition=vector_def,
                    collection_admin_timeout_ms=COLLECTION_ADMIN_TIMEOUT_MS,
                )
                results[coll_name] = f"created ({vector_label})"
            else:
                results[coll_name] = "already_exists"

        for coll_name in (
            COLL_LEGAL_DOCUMENTS,
            COLL_CHAT_SESSIONS,
            COLL_CHAT_MESSAGES,
            COLL_HITL_REVIEWS,
            COLL_AUDIT_LOGS,
        ):
            if coll_name not in existing:
                self.db.create_collection(coll_name)
                results[coll_name] = "created"
            else:
                results[coll_name] = "already_exists"

        return results

    def ensure_vectorize_collection(self, name: str) -> bool:
        """Create a Vectorize collection if missing. Returns True if created."""
        existing = set(self.db.list_collection_names())
        if name in existing:
            return False
        self.db.create_collection(
            name,
            definition=self._vectorize_collection_definition(),
            collection_admin_timeout_ms=COLLECTION_ADMIN_TIMEOUT_MS,
        )
        return True

    def get_collection(self, name: str):
        """Retrieve a collection instance."""
        return self.db.get_collection(name)

    def vectorize_search_articles(
        self,
        query_text: str,
        limit: int = 5,
        filter_dict: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """Semantic search computed server-side by Astra Vectorize.

        No client-side embedding is generated: Astra embeds ``query_text`` and
        compares it against the collection's stored ``$vectorize`` values.
        """
        if not query_text or not query_text.strip():
            raise ValueError("Astra Vectorize search requires a non-empty query text.")
        try:
            coll = self.get_collection(COLL_LEGAL_ARTICLES)
            cursor = coll.find(
                filter=filter_dict or {},
                sort={"$vectorize": query_text},
                limit=limit,
                include_similarity=True,
            )
            return list(cursor)
        except Exception as exc:
            raise AstraVectorizeError(
                f"Astra Vectorize search failed on '{COLL_LEGAL_ARTICLES}': "
                f"{_safe_vectorize_error_reason(exc)}"
            ) from None

    def find_articles_by_metadata(
        self,
        filter_dict: Dict[str, Any],
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """Fetch legal articles by exact metadata filters, without semantic ranking."""
        if not filter_dict:
            raise ValueError("Metadata lookup requires at least one filter.")
        try:
            coll = self.get_collection(COLL_LEGAL_ARTICLES)
            cursor = coll.find(filter=filter_dict, limit=min(max(1, limit), 1000))
            return list(cursor)
        except Exception as exc:
            raise AstraVectorizeError(
                f"Astra metadata lookup failed on '{COLL_LEGAL_ARTICLES}': {exc}"
            ) from exc

    def search_legal_articles(
        self,
        query_text: str,
        *,
        filter_dict: Optional[Dict[str, Any]] = None,
        article_numbers: Optional[List[str]] = None,
        vector_limit: int = 12,
        metadata_limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """Combine scoped Vectorize retrieval with exact article metadata lookup.

        Exact article matches are placed before semantic candidates, then all
        records are de-duplicated by document ID (or law/article as a fallback).
        The method is read-only and does not alter the indexed collection.
        """
        scoped_filter = dict(filter_dict or {})
        vector_matches = self.vectorize_search_articles(
            query_text=query_text,
            limit=min(max(1, vector_limit), 50),
            filter_dict=scoped_filter,
        )

        exact_matches: List[Dict[str, Any]] = []
        for article_number in dict.fromkeys(str(number) for number in (article_numbers or [])):
            if not article_number.isdigit():
                continue
            exact_matches.extend(
                self.find_articles_by_metadata(
                    {**scoped_filter, "article_number": article_number},
                    limit=metadata_limit,
                )
            )

        merged: List[Dict[str, Any]] = []
        positions = {}
        for record in [*exact_matches, *vector_matches]:
            key = record.get("_id") or (
                record.get("law_name"),
                str(record.get("article_number", "")),
            )
            if key in positions:
                # Keep the metadata-first ordering while retaining the actual
                # Vectorize similarity when this article also ranked semantically.
                current = merged[positions[key]]
                if "$similarity" in record:
                    current["$similarity"] = record["$similarity"]
                continue
            positions[key] = len(merged)
            merged.append(record)
        return merged

    def vectorize_search_faq(
        self,
        query_text: str,
        limit: int = 3,
        filter_dict: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """Vectorize semantic search on the FAQ collection."""
        if not query_text or not query_text.strip():
            raise ValueError("Astra Vectorize search requires a non-empty query text.")
        try:
            coll = self.get_collection(COLL_FAQ_ENTRIES)
            cursor = coll.find(
                filter=filter_dict or {},
                sort={"$vectorize": query_text},
                limit=limit,
                include_similarity=True,
            )
            return list(cursor)
        except Exception as exc:
            raise AstraVectorizeError(
                f"Astra Vectorize search failed on '{COLL_FAQ_ENTRIES}': "
                f"{_safe_vectorize_error_reason(exc)}"
            ) from None

    # --- Legacy client-side vector search (kept for rollback/reference) ---
    def vector_search_articles(
        self,
        vector: List[float],
        limit: int = 5,
        filter_dict: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """Perform semantic similarity search on the legacy legal_articles collection."""
        coll = self.get_collection(LEGACY_LEGAL_ARTICLES)
        cursor = coll.find(
            filter=filter_dict or {},
            sort={"$vector": vector},
            limit=limit,
            include_similarity=True,
        )
        return list(cursor)

    def vector_search_faq(
        self,
        vector: List[float],
        limit: int = 3,
        filter_dict: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """Perform similarity search on the legacy faq_entries collection."""
        coll = self.get_collection(LEGACY_FAQ_ENTRIES)
        cursor = coll.find(
            filter=filter_dict or {},
            sort={"$vector": vector},
            limit=limit,
            include_similarity=True,
        )
        return list(cursor)

    def log_audit_event(self, event_type: str, payload: Dict[str, Any]) -> str:
        """Append an immutable audit entry."""
        coll = self.get_collection(COLL_AUDIT_LOGS)
        doc = {
            "event_type": event_type,
            "payload": payload,
        }
        res = coll.insert_one(doc)
        return str(res.inserted_id)
