"""Langflow HTTP Client Adapter for AL-MOUSTACHAR.

Dispatches requests to external or local Langflow AI agent workflows,
manages session state, handles circuit-breaking timeouts and parses structured outputs.
"""

from __future__ import annotations

import os
import json
from typing import Any, Dict, Optional
import httpx
from dotenv import load_dotenv

load_dotenv()

DEFAULT_LANGFLOW_SERVER_URL = "http://localhost:7860"
DEFAULT_TIMEOUT_SECONDS = 12.0


class LangflowClientError(RuntimeError):
    """Raised when an interaction with Langflow fails."""


class LangflowClient:
    """Production client for invoking Langflow flows."""

    def __init__(
        self,
        server_url: Optional[str] = None,
        api_token: Optional[str] = None,
        timeout: Optional[float] = None,
    ):
        self.server_url = (server_url or os.environ.get("LANGFLOW_SERVER_URL", DEFAULT_LANGFLOW_SERVER_URL)).rstrip("/")
        self.api_token = api_token or os.environ.get("AGENTIC_API_TOKEN") or os.environ.get("LANGFLOW_API_TOKEN")
        if timeout is None:
            try:
                timeout = float(os.environ.get("AGENTIC_REQUEST_TIMEOUT_SECONDS", DEFAULT_TIMEOUT_SECONDS))
            except (TypeError, ValueError):
                timeout = DEFAULT_TIMEOUT_SECONDS
        self.timeout = max(0.1, float(timeout))

    def _get_headers(self) -> Dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_token:
            headers["Authorization"] = f"Bearer {self.api_token}"
            headers["x-api-key"] = self.api_token
        return headers

    def ping(self) -> bool:
        """Verify that the Langflow server is responsive."""
        try:
            with httpx.Client(timeout=5.0) as client:
                res = client.get(f"{self.server_url}/health")
                return res.status_code == 200
        except Exception:
            return False

    def run_flow(
        self,
        flow_id: str,
        input_value: str,
        session_id: Optional[str] = None,
        input_type: str = "chat",
        output_type: str = "chat",
        tweaks: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Invoke a Langflow flow and parse its response.

        Args:
            flow_id: Full endpoint URL, UUID, or endpoint name of the workflow.
            input_value: User prompt or text input.
            session_id: Optional conversation/session ID.
            input_type: Input mode (chat/text).
            output_type: Expected output mode.
            tweaks: Component overrides/parameters dictionary.

        Returns:
            Dict containing raw message, parsed JSON if applicable, and status.
        """
        if flow_id.startswith("http://") or flow_id.startswith("https://"):
            endpoint = flow_id
        else:
            endpoint = f"{self.server_url}/api/v1/run/{flow_id}"

        payload: Dict[str, Any] = {
            "input_value": input_value,
            "input_type": input_type,
            "output_type": output_type,
            "tweaks": tweaks or {},
        }
        if session_id:
            payload["session_id"] = session_id

        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(
                    endpoint,
                    json=payload,
                    headers=self._get_headers(),
                )

                if response.status_code < 200 or response.status_code >= 300:
                    # Avoid echoing response bodies: some providers include request
                    # metadata (or credentials) in error details.
                    raise LangflowClientError(f"Agentic AI returned HTTP {response.status_code}")

                try:
                    data = response.json()
                except ValueError as exc:
                    raise LangflowClientError("Agentic AI returned invalid JSON") from exc
                return self._extract_result(data)

        except httpx.TimeoutException as exc:
            raise LangflowClientError(
                f"Agentic AI request timed out after {self.timeout}s"
            ) from exc
        except httpx.RequestError as exc:
            raise LangflowClientError(
                f"Failed to communicate with Agentic AI endpoint: {exc.__class__.__name__}"
            ) from exc

    @staticmethod
    def _find_text(value: Any) -> str:
        """Extract text from common Langflow and agent response envelopes."""
        if isinstance(value, str):
            stripped = value.strip()
            if stripped.startswith(("{", "[")):
                try:
                    return LangflowClient._find_text(json.loads(stripped)) or stripped
                except (ValueError, TypeError):
                    pass
            return value
        if isinstance(value, list):
            for item in value:
                found = LangflowClient._find_text(item)
                if found:
                    return found
            return ""
        if not isinstance(value, dict):
            return ""
        for key in ("text", "answer", "message", "result", "response", "outputs", "results", "artifacts", "data"):
            if key in value:
                found = LangflowClient._find_text(value[key])
                if found:
                    return found
        return ""

    def _extract_result(self, raw_response: Any) -> Dict[str, Any]:
        """Normalize simple and nested Langflow/Agentic AI response payloads."""
        text_value = self._find_text(raw_response)
        if not text_value and isinstance(raw_response, (dict, list)) and raw_response:
            text_value = json.dumps(raw_response, ensure_ascii=False)
        return {
            "text": text_value,
            "session_id": raw_response.get("session_id") if isinstance(raw_response, dict) else None,
            "raw": raw_response,
        }

    def _run_configured_workflow(self, env_key: str, default_name: str, input_value: str,
                                 session_id: Optional[str] = None,
                                 tweaks: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        # Dedicated workflow URLs take precedence; historical flow IDs still work
        # for local Langflow development when no dedicated URL is configured.
        endpoint = os.environ.get(env_key)
        if endpoint:
            return self.run_flow(endpoint, input_value, session_id=session_id, tweaks=tweaks)
        return self.run_flow(default_name, input_value, session_id=session_id, tweaks=tweaks)

    # High-level convenience methods for AL-MOUSTACHAR agents
    def run_legal_agent(
        self,
        question: str,
        session_id: Optional[str] = None,
        tweaks: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        return self._run_configured_workflow("AGENTIC_LEGAL_AGENT_URL", "almoustachar_legal_agent-1", question, session_id, tweaks)

    def run_document_agent(
        self,
        document_text: str,
        session_id: Optional[str] = None,
        tweaks: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        return self._run_configured_workflow("AGENTIC_DOCUMENT_AGENT_URL", "almoustachar_document_agent-1", document_text, session_id, tweaks)

    def run_reflection_agent(
        self,
        payload: str,
        session_id: Optional[str] = None,
        tweaks: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        return self._run_configured_workflow("AGENTIC_REFLECTION_AGENT_URL", "almoustachar_reflection_agent-1", payload, session_id, tweaks)

    def run_fallback_agent(
        self,
        question: str,
        session_id: Optional[str] = None,
        tweaks: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        return self._run_configured_workflow("AGENTIC_FALLBACK_AGENT_URL", "almoustachar_fallback_agent-1", question, session_id, tweaks)

    def run_inheritance_agent(self, payload: str, session_id: Optional[str] = None,
                              tweaks: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        return self._run_configured_workflow("AGENTIC_INHERITANCE_AGENT_URL", "almoustachar_inheritance_agent", payload, session_id, tweaks)
