"""OpenRouter adapter for LLM inference and embeddings in AL-MOUSTACHAR."""

from __future__ import annotations

import os
import requests
from typing import Any, Dict, List, Optional
from backend.config import settings

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_EMBEDDING_MODEL = "openai/text-embedding-3-large"
DEFAULT_CHAT_MODEL = "meta-llama/llama-3.3-70b-instruct"
DEFAULT_FAST_MODEL = "meta-llama/llama-3.1-8b-instruct"


class OpenRouterAPIError(RuntimeError):
    """Actionable error returned by the OpenRouter API."""


def _canonical_embedding_model(model: str) -> str:
    """Normalize the short legacy OpenAI slug to OpenRouter's canonical ID."""
    if model == "text-embedding-3-large":
        return DEFAULT_EMBEDDING_MODEL
    return model


def _http_error_description(status_code: int) -> str:
    return {
        401: "API key rejected; verify OPENROUTER_API_KEY",
        402: "payment required; add credits or enable billing for this OpenRouter account",
        404: "model or API endpoint not found; verify the configured model ID",
        429: "rate limit or provider quota reached",
    }.get(status_code, "OpenRouter provider returned an HTTP error")


class OpenRouterAdapter:
    """Adapter for calling OpenRouter chat completions and embedding endpoints."""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY", "")
        self.chat_model = settings.OPENROUTER_MODEL or DEFAULT_CHAT_MODEL
        self.fast_model = settings.OPENROUTER_FAST_MODEL or DEFAULT_FAST_MODEL
        self.embedding_model = _canonical_embedding_model(
            settings.OPENROUTER_EMBEDDING_MODEL or DEFAULT_EMBEDDING_MODEL
        )
        if not self.api_key:
            # Tolerant initialization for unit testing/mock mode
            pass

    @property
    def headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://almoustachar.ma",
            "X-Title": "AL-MOUSTACHAR Moroccan LegalTech",
        }

    def generate_embedding(
        self,
        text: str,
        model: Optional[str] = None,
        dimensions: int = 1536,
    ) -> List[float]:
        """Generate a dense embedding vector for the given query text."""
        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY is not configured.")

        url = f"{OPENROUTER_BASE_URL}/embeddings"
        active_model = _canonical_embedding_model(model or self.embedding_model)
        payload = {
            "model": active_model,
            "input": text,
            "dimensions": dimensions,
        }
        try:
            resp = requests.post(url, headers=self.headers, json=payload, timeout=30)
        except requests.exceptions.RequestException as exc:
            raise OpenRouterAPIError(
                f"OpenRouter embeddings request failed due to a network/timeout error ({type(exc).__name__})."
            ) from exc
        if not resp.ok:
            raise OpenRouterAPIError(
                f"OpenRouter embeddings request failed with HTTP {resp.status_code}: "
                f"{_http_error_description(resp.status_code)}."
            )
        data = resp.json()
        return data["data"][0]["embedding"]

    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 1500,
    ) -> str:
        """Call OpenRouter LLM for structured or conversational generation with automatic model fallback."""
        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY is not configured.")

        url = f"{OPENROUTER_BASE_URL}/chat/completions"
        primary_model = model or self.chat_model
        candidate_models = [primary_model]
        if self.fast_model and self.fast_model != primary_model:
            candidate_models.append(self.fast_model)

        last_error = None
        for candidate in candidate_models:
            # Adjust max_tokens downwards for fallback model to preserve credits
            toks = max_tokens if candidate == primary_model else min(max_tokens, 800)
            payload = {
                "model": candidate,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": toks,
            }
            try:
                resp = requests.post(url, headers=self.headers, json=payload, timeout=45)
                if resp.status_code == 200:
                    try:
                        data = resp.json()
                        content = data["choices"][0]["message"].get("content")
                    except (AttributeError, IndexError, KeyError, TypeError, ValueError):
                        content = None
                    if isinstance(content, str) and content.strip():
                        return content
                    last_error = "provider returned an empty or malformed completion"
                    continue
                elif resp.status_code in (402, 429):
                    last_error = (
                        f"HTTP {resp.status_code}: "
                        f"{_http_error_description(resp.status_code)}"
                    )
                    continue
                else:
                    resp.raise_for_status()
            except requests.exceptions.RequestException as exc:
                last_error = str(exc)
                continue

        raise RuntimeError(f"OpenRouter inference failed on all candidate models: {last_error}")

    def extract_text_from_image(
        self,
        image_bytes: bytes,
        mime_type: str = "image/jpeg",
        language: str = "fr",
    ) -> str:
        """Extract text from legal document image using OpenRouter vision models."""
        if not self.api_key:
            return ""
        import base64

        b64_img = base64.b64encode(image_bytes).decode("utf-8")
        lang_str = "en arabe" if language == "ar" else "en français"
        prompt = (
            f"Tu es un système OCR juridique de haute précision. "
            f"Extrais fidèlement l'intégralité du texte figurant sur cette image de document juridique marocain (contrat, acte, jugement) {lang_str}. "
            f"Transcris fidèlement tout le contenu sans inventer de clause."
        )
        url = f"{OPENROUTER_BASE_URL}/chat/completions"
        candidate_models = [
            "meta-llama/llama-3.2-11b-vision-instruct",
            "google/gemini-2.0-flash-001",
        ]
        for model in candidate_models:
            payload = {
                "model": model,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:{mime_type};base64,{b64_img}"
                                },
                            },
                        ],
                    }
                ],
                "max_tokens": 1200,
                "temperature": 0.1,
            }
            try:
                resp = requests.post(url, headers=self.headers, json=payload, timeout=25)
                if resp.status_code == 200:
                    data = resp.json()
                    content = data["choices"][0]["message"]["content"].strip()
                    if content and len(content) > 10:
                        return content
            except Exception:
                continue
        return ""

