"""Analysis and perception node for AL-MOUSTACHAR orchestration."""

from __future__ import annotations

import re
from typing import Any, Dict
from orchestration.state import IntentType, WorkflowState

_ARABIC_SCRIPT_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F]")
_HAS_LETTERS_RE = re.compile(r"[A-Za-zÀ-ÿ\u0600-\u06FF]")

_INTENT_KEYWORDS: Dict[str, tuple] = {
    "inheritance_calculation": (
        "héritage", "heritage", "succession", "partage",
        "ميراث", "ورثة", "تركة", "تقاسم",
    ),
    "document_analysis": (
        "document", "attestation", "pdf", "scan", "ocr",
        "وثيقة", "تحليل وثيقة", "مستخرج",
    ),
}


def detect_language(question: str) -> str:
    """Deterministic language detection: Arabic script -> 'ar', otherwise 'fr'."""
    if _ARABIC_SCRIPT_RE.search(question):
        return "ar"
    return "fr"


def detect_intent(question: str) -> str:
    """Deterministic intent detection by keyword matching."""
    if not _HAS_LETTERS_RE.search(question):
        return IntentType.UNKNOWN.value

    normalized = question.lower()
    for intent, keywords in _INTENT_KEYWORDS.items():
        if any(keyword in normalized or keyword in question for keyword in keywords):
            return intent
    return "legal_question"


def analyze_node(state: WorkflowState) -> Dict[str, Any]:
    """Perception: validate the question, detect language and initial intent."""
    question = (state.question or "").strip()
    if not question:
        raise ValueError("analyze_node: question must not be blank")

    return {
        "language": detect_language(question),
        "intent": detect_intent(question),
    }
