"""Groq-first, Gemini-fallback text generation for AL-MOUSTACHAR."""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

import requests

from backend.config import settings

logger = logging.getLogger(__name__)

GROQ_CHAT_COMPLETIONS_URL = "https://api.groq.com/openai/v1/chat/completions"
GEMINI_API_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"


def _http_error_reason(status_code: int) -> str:
    """Return a useful, credential-free reason for a provider HTTP failure."""
    return {
        400: "request rejected (check model ID and request parameters)",
        401: "authentication rejected (check provider key)",
        402: "billing or credit limit reached",
        403: "provider access denied (check model access and API permissions)",
        404: "model or endpoint not found",
        408: "provider request timed out",
        429: "rate limit or provider quota reached",
        500: "provider internal error",
        502: "provider gateway error",
        503: "provider temporarily unavailable",
        504: "provider gateway timed out",
    }.get(status_code, "provider returned an HTTP error")


class LLMProviderError(RuntimeError):
    """Raised when no configured text-generation provider can answer."""


class LLMAdapter:
    """Generate text with the configured primary provider and one fallback."""

    def __init__(self, timeout: Optional[float] = None):
        self.timeout = timeout or settings.LLM_REQUEST_TIMEOUT_SECONDS

    @staticmethod
    def _providers() -> list[str]:
        primary = settings.LLM_PROVIDER if settings.LLM_PROVIDER in {"groq", "gemini"} else "groq"
        return [primary, "gemini" if primary == "groq" else "groq"]

    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 1500,
    ) -> str:
        errors: list[str] = []
        providers = self._providers()
        for provider in providers:
            api_key = settings.GROQ_API_KEY if provider == "groq" else settings.GEMINI_API_KEY
            if not api_key:
                logger.warning("LLM provider %s is not configured; trying fallback", provider)
                errors.append(f"{provider}:not_configured")
                continue

            if model and provider == providers[0]:
                active_model = model
            elif provider == "groq":
                active_model = settings.GROQ_FAST_MODEL if max_tokens <= 300 else settings.GROQ_MODEL
            else:
                active_model = settings.GEMINI_MODEL
            try:
                answer = (
                    self._groq(api_key, active_model, messages, temperature, max_tokens)
                    if provider == "groq"
                    else self._gemini(api_key, active_model, messages, temperature, max_tokens)
                )
                if answer:
                    logger.info("LLM completion succeeded (provider=%s, model=%s)", provider, active_model)
                    return answer
                errors.append(f"{provider}:empty_response")
                logger.warning("LLM provider %s returned an empty response; trying fallback", provider)
            except requests.exceptions.Timeout:
                errors.append(f"{provider}:timeout")
                logger.warning("LLM provider %s timed out; trying fallback", provider)
            except requests.exceptions.RequestException as exc:
                errors.append(f"{provider}:network_{type(exc).__name__}")
                logger.warning(
                    "LLM provider %s network failure (%s); trying fallback",
                    provider,
                    type(exc).__name__,
                )
            except LLMProviderError as exc:
                errors.append(f"{provider}:{exc}")
                logger.warning("LLM provider %s failed (%s); trying fallback", provider, exc)

        raise LLMProviderError("All configured LLM providers failed: " + ", ".join(errors))

    def _groq(
        self,
        api_key: str,
        model: str,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int,
    ) -> str:
        response = requests.post(
            GROQ_CHAT_COMPLETIONS_URL,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            },
            timeout=self.timeout,
        )
        if not response.ok:
            raise LLMProviderError(
                f"HTTP {response.status_code} ({_http_error_reason(response.status_code)})"
            )
        try:
            content = response.json()["choices"][0]["message"].get("content")
        except (AttributeError, IndexError, KeyError, TypeError, ValueError) as exc:
            raise LLMProviderError("invalid response format") from exc
        return content.strip() if isinstance(content, str) else ""

    def _gemini(
        self,
        api_key: str,
        model: str,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int,
    ) -> str:
        system_parts = [m["content"] for m in messages if m.get("role") == "system"]
        contents = [
            {
                "role": "model" if item.get("role") == "assistant" else "user",
                "parts": [{"text": item.get("content", "")}],
            }
            for item in messages
            if item.get("role") != "system" and item.get("content")
        ]
        response = requests.post(
            f"{GEMINI_API_BASE_URL}/{model}:generateContent",
            headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
            json={
                **({"systemInstruction": {"parts": [{"text": "\n\n".join(system_parts)}]}} if system_parts else {}),
                "contents": contents,
                "generationConfig": {
                    "temperature": temperature,
                    "maxOutputTokens": max_tokens,
                },
            },
            timeout=self.timeout,
        )
        if not response.ok:
            raise LLMProviderError(
                f"HTTP {response.status_code} ({_http_error_reason(response.status_code)})"
            )
        try:
            parts = response.json()["candidates"][0]["content"]["parts"]
            content = "\n".join(part.get("text", "") for part in parts if isinstance(part, dict))
        except (AttributeError, IndexError, KeyError, TypeError, ValueError) as exc:
            raise LLMProviderError("invalid response format") from exc
        return content.strip()
