"""Backend application configuration for AL-MOUSTACHAR."""

import os
import secrets
from urllib.parse import urlsplit
from dotenv import load_dotenv

load_dotenv()


def _cors_origins() -> list[str]:
    origins = [
        f"http://{host}:{port}"
        for host in ("localhost", "127.0.0.1")
        for port in (3000, 4173, 5173, 5174, 5175)
    ]
    configured = ",".join((os.getenv("FRONTEND_URL", ""), os.getenv("CORS_ORIGINS", "")))
    for entry in configured.split(","):
        origin = entry.strip().rstrip("/")
        if not origin:
            continue
        try:
            url = urlsplit(origin)
            valid = (
                url.scheme in {"https", "http"} and url.hostname and
                not any((url.username, url.password, url.path, url.query, url.fragment)) and
                "*" not in origin and not any(char.isspace() for char in origin)
            )
            url.port  # Validate port syntax.
        except ValueError:
            valid = False
        if not valid:
            raise RuntimeError("FRONTEND_URL and CORS_ORIGINS must contain explicit HTTP(S) origins.")
        origins.append(origin)
    return list(dict.fromkeys(origins))


class Settings:
    PROJECT_NAME: str = "AL-MOUSTACHAR — Moroccan Intelligent LegalTech"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"

    # JWT Settings
    PRODUCTION: bool = (
        os.getenv("APP_ENV", "development").strip().lower() == "production"
        or bool(os.getenv("RENDER_SERVICE_ID") or os.getenv("RAILWAY_ENVIRONMENT_ID"))
    )
    JWT_SECRET: str = os.getenv("JWT_SECRET", "").strip() or (
        "" if PRODUCTION else secrets.token_urlsafe(48)
    )
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    # Astra DB Settings
    ASTRA_DB_API_ENDPOINT: str = os.getenv("ASTRA_DB_API_ENDPOINT", "")
    ASTRA_DB_APPLICATION_TOKEN: str = os.getenv("ASTRA_DB_APPLICATION_TOKEN", "")

    # Astra DB Vectorize Settings (server-side embeddings)
    # Embeddings are computed by Astra DB through an integrated provider, so the
    # application no longer calls OpenRouter's /embeddings endpoint.
    ASTRA_VECTORIZE_PROVIDER: str = os.getenv("ASTRA_VECTORIZE_PROVIDER", "nvidia")
    ASTRA_VECTORIZE_MODEL: str = os.getenv("ASTRA_VECTORIZE_MODEL", "NV-Embed-QA")
    # Dedicated collections so the legacy 1536-d `legal_articles` collection is
    # never altered or queried by the Vectorize pipeline.
    ASTRA_LEGAL_COLLECTION: str = os.getenv(
        "ASTRA_LEGAL_COLLECTION", "legal_articles_vectorize"
    )
    ASTRA_FAQ_COLLECTION: str = os.getenv(
        "ASTRA_FAQ_COLLECTION", "faq_entries_vectorize"
    )

    # Host allowlist for the MCP HTTP endpoint. Keep localhost defaults for
    # local development; production deployments must add their public API host.
    MCP_ALLOWED_HOSTS: list[str] = [
        host.strip()
        for host in (os.getenv("MCP_ALLOWED_HOSTS") or "localhost:*,127.0.0.1:*,[::1]:*").split(",")
        if host.strip()
    ]

    # Primary and fallback text-generation providers. Secrets are read from the
    # process environment / local .env file and are never logged.
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "groq").strip().lower()
    LLM_REQUEST_TIMEOUT_SECONDS: float = float(
        os.getenv("LLM_REQUEST_TIMEOUT_SECONDS", "20")
    )
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b")
    GROQ_FAST_MODEL: str = os.getenv("GROQ_FAST_MODEL", "openai/gpt-oss-20b")
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    # Legacy OpenRouter configuration remains available for embeddings and
    # backwards compatibility; chat generation no longer prioritizes it.
    OPENROUTER_API_KEY: str = os.getenv("OPENROUTER_API_KEY", "")
    OPENROUTER_MODEL: str = os.getenv(
        "OPENROUTER_MODEL", "meta-llama/llama-3.3-70b-instruct"
    )
    OPENROUTER_FAST_MODEL: str = os.getenv(
        "OPENROUTER_FAST_MODEL", "meta-llama/llama-3.1-8b-instruct"
    )
    OPENROUTER_EMBEDDING_MODEL: str = os.getenv(
        "OPENROUTER_EMBEDDING_MODEL", "openai/text-embedding-3-large"
    )

    # Agentic AI workflows (Langflow-compatible /api/v1/run endpoints).
    AGENTIC_API_TOKEN: str = os.getenv("AGENTIC_API_TOKEN", os.getenv("LANGFLOW_API_TOKEN", ""))
    AGENTIC_REQUEST_TIMEOUT_SECONDS: float = float(
        os.getenv("AGENTIC_REQUEST_TIMEOUT_SECONDS", "12")
    )
    AGENTIC_LEGAL_AGENT_URL: str = os.getenv(
        "AGENTIC_LEGAL_AGENT_URL",
        "https://stg-agentic.abafusion.ai/api/v1/run/almoustachar_legal_agent-1",
    )
    AGENTIC_REFLECTION_AGENT_URL: str = os.getenv(
        "AGENTIC_REFLECTION_AGENT_URL",
        "https://stg-agentic.abafusion.ai/api/v1/run/almoustachar_reflection_agent-1",
    )
    AGENTIC_INHERITANCE_AGENT_URL: str = os.getenv(
        "AGENTIC_INHERITANCE_AGENT_URL",
        "https://stg-agentic.abafusion.ai/api/v1/run/almoustachar_inheritance_agent",
    )
    AGENTIC_FALLBACK_AGENT_URL: str = os.getenv(
        "AGENTIC_FALLBACK_AGENT_URL",
        "https://stg-agentic.abafusion.ai/api/v1/run/almoustachar_fallback_agent-1",
    )
    AGENTIC_DOCUMENT_AGENT_URL: str = os.getenv(
        "AGENTIC_DOCUMENT_AGENT_URL",
        "https://stg-agentic.abafusion.ai/api/v1/run/almoustachar_document_agent-1",
    )

    # CORS
    CORS_ORIGINS: list[str] = _cors_origins()


settings = Settings()
