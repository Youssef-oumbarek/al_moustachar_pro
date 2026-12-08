"""Model Context Protocol (MCP) Client Adapter for AL-MOUSTACHAR.

Provides a unified interface for invoking AL-MOUSTACHAR MCP tools either:
1. In-process (zero network overhead, instant fallback)
2. Over HTTP/SSE transport (for decoupled microservices or Docker networking)
"""

from __future__ import annotations

import logging
import os
from typing import Any, Dict, List, Optional
import anyio

logger = logging.getLogger("al_moustachar.mcp_client")

DEFAULT_MCP_SERVER_URL = "http://localhost:8000/mcp"


class MCPClientError(RuntimeError):
    """Raised when an MCP tool invocation fails."""


class ALMoustacharMCPClient:
    """Client for calling AL-MOUSTACHAR MCP Server tools."""

    def __init__(
        self,
        server_url: Optional[str] = None,
        use_in_process: bool = True,
        timeout: float = 30.0,
    ):
        self.server_url = (server_url or os.environ.get("MCP_SERVER_URL", DEFAULT_MCP_SERVER_URL)).rstrip("/")
        self.use_in_process = use_in_process
        self.timeout = timeout

    def call_tool(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Invoke an MCP tool with synchronous or in-process execution.

        Falls back gracefully if anything fails.
        """
        # 1. Try In-Process invocation first (fastest and most reliable)
        if self.use_in_process:
            try:
                from mcp_server.server import (
                    moroccan_legal_search,
                    calculate_moudawana_inheritance,
                    audit_legal_document,
                    verify_legal_citations,
                )

                tool_map = {
                    "moroccan_legal_search": moroccan_legal_search,
                    "calculate_moudawana_inheritance": calculate_moudawana_inheritance,
                    "audit_legal_document": audit_legal_document,
                    "verify_legal_citations": verify_legal_citations,
                }

                if name in tool_map:
                    return tool_map[name](**arguments)
                else:
                    raise MCPClientError(f"Unknown MCP tool: {name}")

            except Exception as exc:
                logger.warning("In-process MCP tool '%s' failed: %s", name, exc)

        # 2. Try HTTP/SSE transport if in-process is disabled or failed
        try:
            import httpx

            url = f"{self.server_url}/tools/call"
            with httpx.Client(timeout=self.timeout) as client:
                res = client.post(url, json={"name": name, "arguments": arguments})
                if res.status_code == 200:
                    return res.json()
                else:
                    raise MCPClientError(f"HTTP {res.status_code}: {res.text}")
        except Exception as exc:
            raise MCPClientError(f"Failed to invoke MCP tool '{name}' at {self.server_url}: {exc}") from exc

    # High-level convenience helpers
    def search_laws(self, query: str, domain: Optional[str] = None, limit: int = 5) -> Dict[str, Any]:
        return self.call_tool("moroccan_legal_search", {"query": query, "domain": domain, "limit": limit})

    def calculate_inheritance(self, **kwargs) -> Dict[str, Any]:
        return self.call_tool("calculate_moudawana_inheritance", kwargs)

    def audit_document(self, document_text: str, language: str = "fr") -> Dict[str, Any]:
        return self.call_tool("audit_legal_document", {"document_text": document_text, "language": language})

    def verify_citations(self, question: str, answer: str, claimed_sources: List[str], language: str = "fr") -> Dict[str, Any]:
        return self.call_tool("verify_legal_citations", {
            "question": question,
            "answer": answer,
            "claimed_sources": claimed_sources,
            "language": language,
        })
