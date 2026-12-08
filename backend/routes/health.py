"""Health check and readiness probe endpoints."""

from fastapi import APIRouter
from backend.config import settings
from orchestration.adapters.astra_client import AstraDBAdapter

router = APIRouter(tags=["Santé & Monitoring"])


@router.get("/live")
def liveness():
    """Local probe for deployment startup, independent of external providers."""
    return {"status": "ok"}


@router.get("/health")
def health_check():
    """Comprehensive service health status."""
    astra_status = "unreachable"
    astra_collections = []
    try:
        if settings.ASTRA_DB_API_ENDPOINT and settings.ASTRA_DB_APPLICATION_TOKEN:
            adapter = AstraDBAdapter()
            info = adapter.ping()
            astra_status = info.get("status", "connected")
            astra_collections = info.get("collections", [])
    except Exception:
        astra_status = "unreachable"

    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "services": {
            "astra_db": {
                "status": astra_status,
                "collections_count": len(astra_collections),
            },
            "openrouter": {
                "configured": bool(settings.OPENROUTER_API_KEY),
            },
            "llm": {
                "primary_provider": settings.LLM_PROVIDER,
                "groq_configured": bool(settings.GROQ_API_KEY),
                "gemini_fallback_configured": bool(settings.GEMINI_API_KEY),
            },
        },
    }
