"""Shared LangGraph state schema for the AL-MOUSTACHAR main workflow.

Owner: Youssef Oumbarek (Technical Lead & LangGraph Engineer).

This module is the single source of truth for the state that flows through
the LangGraph StateGraph and that is exchanged with:

- Ayman: FastAPI invocation of the graph (see contracts/graph_invocation.schema.json)
- Younes: Legal Agent I/O contract (provisional)
- Amal:  Document Agent I/O contract (provisional)
- Samia: UI statuses (processing / completed / needs_review / rejected / failed)

PROVISIONAL DECISIONS (to be validated with the team — see orchestration/README.md):
- MAX_ITERATIONS = 3 for the bounded auto-correction loop.
- HARD_ITERATION_CAP = 5 is the schema-level safety bound.
- ``agent_result`` is an opaque dict until per-agent JSON contracts are frozen.
- ``SourceReference`` fields must be aligned with the corpus Data Schema v1.0.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

# --- Bounded loop constants -------------------------------------------------

#: Maximum number of auto-correction / reflection iterations before the
#: workflow must terminate with a degraded-but-explicit result.
MAX_ITERATIONS = 3

#: Hard schema-level upper bound for ``iteration_count``. Exists so that a
#: buggy node can never drive the state into an unbounded loop.
HARD_ITERATION_CAP = 5


class LanguageCode(str, Enum):
    """Supported interface languages (requirement F-01). Any other value is rejected."""

    FRENCH = "fr"
    ARABIC = "ar"


class IntentType(str, Enum):
    """Intent detected by the future ``analyze`` node (naming is provisional)."""

    LEGAL_QUESTION = "legal_question"
    DOCUMENT_ANALYSIS = "document_analysis"
    INHERITANCE_CALCULATION = "inheritance_calculation"
    UNKNOWN = "unknown"


class SelectedAgent(str, Enum):
    """Value of ``selected_agent`` set by the Supervisor/Router node."""

    LEGAL_AGENT = "legal_agent"
    DOCUMENT_AGENT = "document_agent"
    INHERITANCE_CALCULATOR = "inheritance_calculator"
    FALLBACK = "fallback"


class WorkflowStatus(str, Enum):
    """Global workflow status shared with the frontend.

    IMPORTANT: these are the *global* UI statuses (contract with Samia).
    They are deliberately kept in a separate enum from agent-level statuses
    so the two nomenclatures are never mixed in the same field.
    """

    PROCESSING = "processing"
    COMPLETED = "completed"
    NEEDS_REVIEW = "needs_review"
    REJECTED = "rejected"
    FAILED = "failed"


class AgentStatus(str, Enum):
    """PROVISIONAL agent-level statuses (contracts with Younes / Amal).

    Kept here for contract documentation only. ``WorkflowState`` does not use
    it directly: ``agent_result`` stays an opaque dict until the per-agent
    contracts are validated by the team.
    """

    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    NEEDS_REVIEW = "needs_review"
    FAILED = "failed"
    TIMEOUT = "timeout"


class HITLDecision(str, Enum):
    """Outcome of the human-in-the-loop review (naming is provisional)."""

    NOT_REQUIRED = "not_required"
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class SourceReference(BaseModel):
    """A single traceable legal source attached to an answer (F-03 / F-04).

    PROVISIONAL: field names must be aligned with the corpus Data Schema
    v1.0. The current corpus sample only exposes ``reference`` / ``contenu``,
    with no document identity — hence the explicit ``document_id`` here.
    """

    model_config = ConfigDict(extra="forbid")

    document_id: str = Field(
        ...,
        min_length=1,
        description="Stable identifier of the source legal document (slug or UUID).",
    )
    document_title: Optional[str] = Field(
        None,
        description="Human-readable title of the source document.",
    )
    article_reference: str = Field(
        ...,
        min_length=1,
        description='Article reference inside the document, e.g. "المادة 5".',
    )
    content_excerpt: str = Field(
        ...,
        min_length=1,
        description="Verbatim excerpt of the retrieved passage. Never fabricated.",
    )
    language: Optional[LanguageCode] = Field(
        None,
        description="Language of the source text.",
    )
    source_url: Optional[str] = Field(
        None,
        description="Optional URL to the official source, when available.",
    )


class ErrorEntry(BaseModel):
    """Structured, non-fatal error accumulated by orchestration nodes (F-10)."""

    model_config = ConfigDict(extra="forbid")

    code: str = Field(
        ...,
        min_length=1,
        description="Stable machine-readable code, e.g. AGENT_TIMEOUT, NO_SOURCES_FOUND.",
    )
    message: str = Field(
        ...,
        min_length=1,
        description="Human-readable message. Never include secrets or personal data.",
    )
    node: Optional[str] = Field(
        None,
        description="Graph node that produced the error, e.g. 'legal_agent_node'.",
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="UTC timestamp of the error.",
    )


class WorkflowState(BaseModel):
    """Shared state flowing through the LangGraph StateGraph.

    Design notes:
    - Pydantic v2 model (strict validation) instead of a raw TypedDict, so
      invalid states fail fast at node boundaries (F-07, F-10).
    - ``use_enum_values=True``: serialized values are plain strings, which
      keeps the state JSON-serializable for the FastAPI/PostgreSQL exchange.
    - ``extra="forbid"``: unknown keys are rejected (strict input validation).

    Functional fields come from section 1 of the Mission 1 brief; technical
    fields support the bounded loops and the HITL flow.
    """

    model_config = ConfigDict(
        extra="forbid",
        use_enum_values=True,
        validate_assignment=True,
    )

    # --- Functional fields (Mission 1 brief, section 1) ---

    question: str = Field(
        ...,
        min_length=1,
        description="User question in Arabic or French. Required, never blank.",
    )
    language: Optional[LanguageCode] = Field(
        None,
        description="Request language. None until detected; only 'ar' / 'fr' are accepted.",
    )
    session_id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        description="Ephemeral session identifier (UUID v4).",
    )
    intent: Optional[IntentType] = Field(
        None,
        description="Intent set by the 'analyze' node (Perception).",
    )
    selected_agent: Optional[SelectedAgent] = Field(
        None,
        description="Agent chosen by the Supervisor/Router.",
    )
    agent_result: Optional[Dict[str, Any]] = Field(
        None,
        description=(
            "Raw structured result returned by the selected agent. Opaque dict "
            "until the per-agent contracts (Younes / Amal) are frozen."
        ),
    )
    sources: List[SourceReference] = Field(
        default_factory=list,
        description=(
            "Traceable sources backing the answer (F-03/F-04). "
            "An empty list means 'no evidence' and must lead to abstention."
        ),
    )
    confidence: Optional[float] = Field(
        None,
        ge=0.0,
        le=1.0,
        description="Confidence score in [0.0, 1.0]. Thresholds are provisional.",
    )
    requires_human_review: bool = Field(
        False,
        description="True when the workflow must be suspended for HITL (F-08).",
    )
    final_answer: Optional[str] = Field(
        None,
        description="Final user-facing answer, set by the 'finalize' node.",
    )
    errors: List[ErrorEntry] = Field(
        default_factory=list,
        description="Structured, non-fatal errors accumulated during execution.",
    )

    # --- Technical / orchestration fields ---

    iteration_count: int = Field(
        default=0,
        ge=0,
        le=HARD_ITERATION_CAP,
        description=(
            "Auto-correction loop counter. The loop is bounded by "
            f"MAX_ITERATIONS={MAX_ITERATIONS}; the schema hard cap is "
            f"{HARD_ITERATION_CAP}."
        ),
    )
    status: WorkflowStatus = Field(
        default=WorkflowStatus.PROCESSING,
        description="Global workflow status (UI contract with Samia).",
    )
    hitl_decision: HITLDecision = Field(
        default=HITLDecision.NOT_REQUIRED,
        description="Human review decision for the current run.",
    )

    @field_validator("question")
    @classmethod
    def _question_not_blank(cls, value: str) -> str:
        """Reject blank / whitespace-only questions and normalize spaces."""
        stripped = value.strip()
        if not stripped:
            raise ValueError("question must not be blank or whitespace-only")
        return stripped
