"""Reflection and quality control node for AL-MOUSTACHAR orchestration."""

from __future__ import annotations

import json
import logging
from typing import Any, Dict
from orchestration.nodes.legal import is_legal_abstention
from orchestration.state import (
    HARD_ITERATION_CAP,
    MAX_ITERATIONS,
    WorkflowState,
    WorkflowStatus,
)

logger = logging.getLogger(__name__)


def reflection_node(state: WorkflowState) -> Dict[str, Any]:
    """Evaluates the candidate answer and increments bounded iteration count.

    Invariants:
    - iteration_count increments by 1.
    - If iteration_count reaches MAX_ITERATIONS (3), loops terminate with explicit abstention.
    - Hard cap (5) is enforced at the schema level by Pydantic.
    """
    next_iteration = state.iteration_count + 1
    extra: Dict[str, Any] = {}
    context_data = getattr(state, "context", None)
    context_data = context_data if isinstance(context_data, dict) else {}
    candidate_answer = context_data.get("candidate_answer", state.final_answer)
    candidate_sources = context_data.get("candidate_sources", state.sources)
    candidate_confidence = context_data.get("candidate_confidence", state.confidence)
    abstention_detected = not candidate_sources or (
        candidate_answer is not None and is_legal_abstention(candidate_answer)
    )
    if abstention_detected:
        try:
            capped_confidence = min(float(candidate_confidence or 0.0), 0.35)
        except (TypeError, ValueError):
            capped_confidence = 0.0
        return {
            "iteration_count": min(next_iteration, HARD_ITERATION_CAP),
            "status": WorkflowStatus.NEEDS_REVIEW.value,
            "confidence": capped_confidence,
            "requires_human_review": True,
            "abstention_detected": True,
            "sources": state.sources,
        }

    if isinstance(context_data, dict) and context_data.get("use_agentic_reflection"):
        try:
            from orchestration.adapters.llm_client import LLMAdapter

            review_payload = {
                "question": state.question,
                "language": state.language or "fr",
                "candidate_answer": candidate_answer or "",
                "sources": candidate_sources or [],
                "confidence": candidate_confidence,
            }
            review_text = LLMAdapter().chat_completion(
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "Tu es un contrôleur qualité juridique. Vérifie uniquement si la réponse est "
                            "étayée par les sources fournies et si une revue humaine est nécessaire. "
                            "Ne réécris pas la réponse et n'ajoute aucune règle. Retourne uniquement un JSON "
                            "valide avec requires_human_review (bool) et reason (courte chaîne), dans la langue demandée."
                        ),
                    },
                    {"role": "user", "content": json.dumps(review_payload, ensure_ascii=False)},
                ],
                temperature=0,
                max_tokens=220,
            )
            extra["agentic_review"] = review_text
            try:
                parsed = json.loads(review_text)
                if isinstance(parsed, dict) and isinstance(parsed.get("requires_human_review"), bool):
                    extra["agentic_requires_human_review"] = parsed["requires_human_review"]
            except ValueError:
                logger.warning("LLM reflection returned non-JSON; retaining deterministic review")
                extra["agentic_requires_human_review"] = True
        except Exception as exc:
            logger.warning(
                "LLM reflection failed (%s); retaining deterministic review",
                type(exc).__name__,
            )
            # A missing second opinion must never be interpreted as approval.
            extra["agentic_requires_human_review"] = True

    # If sources are present and confidence is sufficient, mark validated
    if state.sources and (state.confidence is None or state.confidence >= 0.7):
        return {
            **extra,
            "iteration_count": min(next_iteration, HARD_ITERATION_CAP),
            "status": WorkflowStatus.COMPLETED.value,
        }

    # If max iterations exceeded, stop looping and force abstention
    if next_iteration >= MAX_ITERATIONS:
        return {
            **extra,
            "iteration_count": min(next_iteration, HARD_ITERATION_CAP),
            "sources": [],  # Clear to trigger explicit abstention in validate_node
            "status": WorkflowStatus.COMPLETED.value,
        }

    return {
        **extra,
        "iteration_count": min(next_iteration, HARD_ITERATION_CAP),
        "status": WorkflowStatus.PROCESSING.value,
    }
