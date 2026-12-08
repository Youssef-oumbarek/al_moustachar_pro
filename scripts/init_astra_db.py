"""Script to initialize Astra DB collections for AL-MOUSTACHAR.

By default the legal and FAQ collections are created with Astra Vectorize, so
embeddings are computed server-side by the configured provider
(``ASTRA_VECTORIZE_PROVIDER`` / ``ASTRA_VECTORIZE_MODEL``).

Use ``--legacy-vector`` only to recreate the old client-side vector collections
(they require an explicit dimension and expect documents with ``$vector``).
"""

import argparse
import sys

from orchestration.adapters.astra_client import AstraDBAdapter
from backend.config import settings


def main():
    parser = argparse.ArgumentParser(description="Initialize Astra DB collections.")
    parser.add_argument(
        "--legacy-vector",
        action="store_true",
        help="Create legacy client-side vector collections instead of Vectorize.",
    )
    parser.add_argument(
        "--dimension",
        type=int,
        default=1536,
        help="Vector dimension for --legacy-vector collections (default: 1536).",
    )
    args = parser.parse_args()

    print("Connecting to Astra DB...")
    adapter = AstraDBAdapter()
    ping_info = adapter.ping()
    print(f"Ping successful: {ping_info}")

    mode = "legacy client-side vectors" if args.legacy_vector else "Astra Vectorize"
    print(f"Initializing collections ({mode}, idempotent)...")
    if not args.legacy_vector:
        print(
            f"Vectorize provider='{settings.ASTRA_VECTORIZE_PROVIDER}' "
            f"model='{settings.ASTRA_VECTORIZE_MODEL}'"
        )

    results = adapter.init_collections(
        vector_dimension=args.dimension,
        vectorize=not args.legacy_vector,
    )
    for coll, status in results.items():
        print(f" - {coll}: {status}")

    collections_now = adapter.db.list_collection_names()
    print(f"\nCurrent collections in Astra DB: {collections_now}")
    print("Astra DB initialization complete.")


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    main()
