"""Inheritance calculation node for AL-MOUSTACHAR orchestration."""

from __future__ import annotations

from typing import Any, Dict
from orchestration.nodes.legal import (
    AgentExecutionError,
    MOCK_ERROR_MARKER,
    run_simulated_agent,
)
from orchestration.state import (
    AgentStatus,
    ErrorEntry,
    SelectedAgent,
    WorkflowState,
    WorkflowStatus,
)

ERROR_CODE_INHERITANCE_NOT_AVAILABLE = "INHERITANCE_RULES_NOT_VALIDATED"


def inheritance_node(state: WorkflowState) -> Dict[str, Any]:
    """Controlled placeholder for inheritance calculation.

    Refuses calculation without validated rules and structured heir data.
    """
    if MOCK_ERROR_MARKER in state.question:
        return run_simulated_agent(
            state,
            agent_name=SelectedAgent.INHERITANCE_CALCULATOR.value,
            node_name=SelectedAgent.INHERITANCE_CALCULATOR.value,
            producer=lambda s: (_ for _ in ()).throw(
                AgentExecutionError("Simulated inheritance calculator failure (mock test hook).")
            ),
        )

    context_data = getattr(state, "context", None)
    if isinstance(context_data, dict) and "inheritance_input" in context_data:
        try:
            from agents.inheritance_agent.calculator import calculate_inheritance
            inp = dict(context_data["inheritance_input"])
            requested_language = inp.get("language") or getattr(state, "language", None)
            if requested_language:
                language = "ar" if str(requested_language).lower().startswith("ar") else "fr"
            else:
                # No explicit language: infer it from the Arabic script in the question.
                language = (
                    "ar"
                    if any("\u0600" <= char <= "\u06ff" for char in (state.question or ""))
                    else "fr"
                )
            inp["language"] = language
            inp.setdefault("has_surviving_husband", False)
            res = calculate_inheritance(**inp)
            labels = {
                "fr": {
                    "title": "### Calcul successoral (Moudawana)",
                    "net": "Net de la succession",
                    "base": "Base du problème",
                    "case": "Type de succession",
                    "shares": "#### Parts des héritiers",
                    "invalid": "Répartition invalide",
                },
                "ar": {
                    "title": "### حساب التركة الشرعي (الميراث المغربي)",
                    "net": "صافي التركة",
                    "base": "أصل المسألة",
                    "case": "نوع المسألة",
                    "shares": "#### الأنصبة",
                    "invalid": "توزيع غير صالح",
                },
            }[language]
            lines = [
                f"{labels['title']}\n",
                f"- **{labels['net']}** : {res.net_estate:,.2f} MAD",
                f"- **{labels['base']}** : {res.problem_base}",
                f"- **{labels['case']}** : {res.case_type_label}",
            ]
            if not res.is_valid:
                lines.append(f"- **{labels['invalid']}** : {res.validation_message or ''}")
            lines.append(f"\n{labels['shares']} :")
            lines.extend(
                f"- {s.heir_title} : {s.share_fraction} — {s.net_amount_mad:,.2f} MAD"
                for s in res.heir_shares
            )
            lines.append(f"\n*{res.disclaimer}*")
            answer = "\n".join(lines)
            return {
                "agent_result": {
                    "agent": SelectedAgent.INHERITANCE_CALCULATOR.value,
                    "status": AgentStatus.COMPLETED.value,
                    "answer": answer,
                    "sources": res.legal_references,
                    "confidence": 0.98,
                    "error": None,
                },
                "sources": res.legal_references,
                "confidence": 0.98,
                "status": WorkflowStatus.PROCESSING.value,
            }
        except Exception as exc:
            entry = ErrorEntry(
                code="INHERITANCE_CALCULATION_ERROR",
                message=str(exc),
                node=SelectedAgent.INHERITANCE_CALCULATOR.value,
            )
            return {
                "agent_result": {
                    "agent": SelectedAgent.INHERITANCE_CALCULATOR.value,
                    "status": AgentStatus.FAILED.value,
                    "answer": None,
                    "sources": [],
                    "confidence": 0.0,
                    "error": str(exc),
                },
                "errors": [*state.errors, entry],
                "status": WorkflowStatus.FAILED.value,
            }

    entry = ErrorEntry(
        code=ERROR_CODE_INHERITANCE_NOT_AVAILABLE,
        message=(
            "Inheritance calculation cannot be performed: required heir/estate "
            "data is not available in the workflow state and the legal rules "
            "are not validated yet."
        ),
        node=SelectedAgent.INHERITANCE_CALCULATOR.value,
    )
    failed_result = {
        "agent": SelectedAgent.INHERITANCE_CALCULATOR.value,
        "status": AgentStatus.FAILED.value,
        "answer": None,
        "sources": [],
        "confidence": 0.0,
        "error": ERROR_CODE_INHERITANCE_NOT_AVAILABLE,
    }
    return {
        "agent_result": failed_result,
        "errors": [*state.errors, entry],
        "status": WorkflowStatus.FAILED.value,
    }
