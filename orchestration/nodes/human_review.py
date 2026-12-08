"""Human-in-the-Loop (HITL) review node for AL-MOUSTACHAR orchestration."""

from __future__ import annotations

import logging
from typing import Any, Dict
from orchestration.state import (
    WorkflowState,
    WorkflowStatus,
)

logger = logging.getLogger(__name__)


def human_review_node(state: WorkflowState) -> Dict[str, Any]:
    """Flag request for Jurist Human-in-the-Loop review.

    Triggered when:
    - Confidence is below threshold (< 0.6)
    - Ambiguity or contradiction detected in legal interpretation
    - Explicitly requested by user or agent
    """
    logger.info("Session %s flagged for Human Review.", state.session_id)
    return {
        "status": WorkflowStatus.NEEDS_REVIEW.value,
        "requires_human_review": True,
    }
