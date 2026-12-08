"""Main FastAPI entrypoint for AL-MOUSTACHAR Backend."""

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from backend.config import settings
from backend.database import Base, engine, run_sqlite_migrations
from backend.routes import auth, chat, documents, health, inheritance, reviews, efiling, mediation
from mcp_server.server import app as mcp_app, mcp_server

_MCP_MOUNT_ENABLED = not os.environ.get("DISABLE_MCP_MOUNT") and (
    not settings.PRODUCTION or bool(os.environ.get("MCP_ALLOWED_HOSTS", "").strip())
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize persistence and start the optional MCP session manager."""
    if settings.PRODUCTION and len(settings.JWT_SECRET) < 32:
        raise RuntimeError("Production requires a JWT_SECRET of at least 32 characters.")
    if settings.PRODUCTION and (
        not os.getenv("DATABASE_URL", "").startswith("sqlite:////") or
        ":memory:" in os.getenv("DATABASE_URL", "")
    ):
        raise RuntimeError("Production requires DATABASE_URL pointing to an absolute SQLite file on a persistent volume.")
    Base.metadata.create_all(bind=engine)
    run_sqlite_migrations()
    if _MCP_MOUNT_ENABLED:
        async with mcp_server.session_manager.run():
            yield
    else:
        yield

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Backend API REST et orchestrateur Agentic AI pour la plateforme LegalTech marocaine AL-MOUSTACHAR.",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)


@app.exception_handler(RequestValidationError)
async def redact_auth_validation(request: Request, exc: RequestValidationError):
    if request.url.path.rstrip("/") in {
        f"{settings.API_V1_STR}/auth/register", f"{settings.API_V1_STR}/auth/login",
    }:
        return JSONResponse(status_code=422, content={
            "detail": [
                {key: error[key] for key in ("loc", "msg", "type")}
                for error in exc.errors()
            ],
        })
    return await request_validation_exception_handler(request, exc)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount Routes under /api/v1
app.include_router(health.router, prefix=settings.API_V1_STR)
app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(chat.router, prefix=settings.API_V1_STR)
app.include_router(inheritance.router, prefix=settings.API_V1_STR)
app.include_router(documents.router, prefix=settings.API_V1_STR)
app.include_router(reviews.router, prefix=settings.API_V1_STR)
app.include_router(efiling.router, prefix=settings.API_V1_STR)
app.include_router(mediation.router, prefix=settings.API_V1_STR)

# Model Context Protocol (MCP) Integration
if _MCP_MOUNT_ENABLED:
    app.mount("/mcp", mcp_app)


@app.get("/api/v1/mcp/tools", tags=["Model Context Protocol (MCP)"])
def list_mcp_tools():
    """List available Moroccan LegalTech MCP tools and their capabilities."""
    tools = mcp_server._tool_manager.list_tools()
    return {
        "status": "online" if _MCP_MOUNT_ENABLED else "disabled",
        "protocol": "Model Context Protocol (MCP)",
        "server_name": mcp_server.name,
        "endpoint": "/mcp/",
        "transport": "Streamable HTTP",
        "tools_count": len(tools),
        "tools": [
            {
                "name": t.name,
                "description": t.description,
            }
            for t in tools
        ],
    }


@app.get("/")
def root():
    return {
        "message": "Bienvenue sur l'API AL-MOUSTACHAR (المستشار القانوني المغربي)",
        "docs": "/docs",
        "version": settings.VERSION,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
