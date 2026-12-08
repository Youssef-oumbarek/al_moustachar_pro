"""Legal Agent node for AL-MOUSTACHAR orchestration."""

from __future__ import annotations

import logging
import re
import unicodedata
from typing import Any, Callable, Dict
from orchestration.state import (
    AgentStatus,
    ErrorEntry,
    SelectedAgent,
    WorkflowState,
    WorkflowStatus,
)

MOCK_ERROR_MARKER = "[simulate_agent_error]"
ERROR_CODE_AGENT_FAILED = "AGENT_FAILED"

MOCK_TEST_ANSWER_FR = (
    "[RÉPONSE DE TEST FICTIVE — mock_agent] Ceci n'est pas une réponse "
    "juridique réelle ni un contenu légal authentique."
)
logger = logging.getLogger(__name__)

MOUDAWANA_LAW_FILTER = {"law_name": "مدونة الأسرة"}
MOUDAWANA_TERMS = (
    "moudawana", "mudawwana", "code de la famille", "family code",
    "divorce", "discorde", "chikak", "chikaq", "chiqaq", "shiqaq",
    "شقاق", "مدونة الأسرة", "consentement mutuel",
    "divorce par consentement", "mutual consent", "الطلاق بالتراضي",
    "طلاق بالتراضي", "الطلاق الاتفاقي", "الطلاق الاتفاق", "اتفاقي",
    "التراضي", "khul", "khula", "khol", "خلع", "التطليق", "الطلاق",
)
ARTICLE_REFERENCE_RE = re.compile(
    r"(?:articles?|art\.?|المواد|المادة)\s*(?:n[o°º]?\s*)?"
    r"(\d{1,3})(?:\s*(?:à|a|au|[-–—]|إلى|الى|حتى)\s*(\d{1,3}))?",
    re.IGNORECASE,
)
ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
ARABIC_MARKS_RE = re.compile(r"[\u064b-\u065f\u0670]")
ABSTENTION_MARKERS = (
    "textes juridiques officiels fournis sont insuffisants",
    "textes juridiques officiels fournis insuffisants",
    "textes juridiques insuffisants",
    "sources juridiques insuffisantes",
    "insuffisance des textes juridiques",
    "informations juridiques insuffisantes",
    "impossible de répondre",
    "impossible de repondre",
    "je ne peux pas répondre",
    "je ne peux pas repondre",
    "je ne peux donc pas répondre",
    "je ne peux donc pas repondre",
    "je ne suis pas en mesure de répondre",
    "aucun texte juridique pertinent",
    "aucune source juridique vérifiable",
    "aucune source juridique verifiable",
    "المعلومات غير كافية",
    "المعطيات غير كافية",
    "النصوص القانونية غير كافية",
    "النصوص غير كافية",
    "لا يمكن تحديد",
    "لا يمكن الإجابة",
    "لا يمكن الاجابة",
    "لا أستطيع الإجابة",
    "لا استطيع الاجابة",
    "لا تتوفر مصادر قانونية",
    "لم أعثر على نص قانوني",
    "لم اعثر على نص قانوني",
)


def is_legal_abstention(answer: Any) -> bool:
    """Return whether an answer explicitly abstains for lack of legal evidence."""
    if not answer or not str(answer).strip():
        return True
    normalized = unicodedata.normalize("NFKC", str(answer)).casefold()
    normalized = ARABIC_MARKS_RE.sub("", normalized)
    normalized = re.sub(r"\s+", " ", normalized)
    if any(marker in normalized for marker in ABSTENTION_MARKERS):
        return True
    return bool(
        re.search(
            r"(?:textes?|sources?|informations?)\b.{0,100}\b(?:insuffisant\w*|incomplet\w*)\b",
            normalized,
        )
    )


def detect_legal_retrieval_scope(question: str) -> tuple[Dict[str, str], list[str]]:
    """Identify Moudawana questions and explicit/topic-implied article numbers."""
    normalized = unicodedata.normalize("NFKC", question or "").casefold()
    normalized = normalized.translate(ARABIC_DIGITS)
    normalized = ARABIC_MARKS_RE.sub("", normalized)
    is_moudawana = any(term in normalized for term in MOUDAWANA_TERMS)

    article_numbers = set()
    for match in ARTICLE_REFERENCE_RE.finditer(normalized):
        start, end = int(match.group(1)), int(match.group(2) or match.group(1))
        if 1 <= start <= 400 and 1 <= end <= 400:
            lower, upper = sorted((start, end))
            article_numbers.update(str(number) for number in range(lower, upper + 1))

    # Topic hints compensate for Arabic/French wording that often omits formal
    # article references, while exact references supplied by the user remain.
    if is_moudawana:
        if any(term in normalized for term in ("chikak", "chikaq", "شقاق")):
            article_numbers.update(("94", "95", "96", "97"))
        if any(term in normalized for term in ("khul", "khula", "khol", "خلع")):
            article_numbers.update(("115", "116", "117", "118", "119", "120"))
        elif any(term in normalized for term in (
            "consentement mutuel", "divorce par consentement", "mutual consent",
            "الطلاق بالتراضي", "طلاق بالتراضي", "الطلاق الاتفاقي", "الطلاق الاتفاق",
            "اتفاقي", "التراضي",
        )):
            article_numbers.add("114")

    return (dict(MOUDAWANA_LAW_FILTER) if is_moudawana else {}), sorted(
        article_numbers, key=int
    )


def select_legal_evidence(
    matches: list[Dict[str, Any]], preferred_articles: list[str], limit: int = 6
) -> list[Dict[str, Any]]:
    """Prioritize requested/topic articles, then the strongest vector matches."""
    preferred = set(preferred_articles)
    unique = {}
    for match in matches:
        if not (match.get("source_contenu") or match.get("content")):
            continue
        if not match.get("law_name") or not match.get("article_number"):
            continue
        key = match.get("_id") or (
            match.get("law_name"), str(match.get("article_number"))
        )
        current = unique.get(key)
        if current is None or match.get("$similarity", -1) > current.get("$similarity", -1):
            unique[key] = match
    ordered = list(unique.values())
    ordered.sort(
        key=lambda match: (
            0 if str(match.get("article_number")) in preferred else 1,
            -float(match.get("$similarity", 0.0) or 0.0),
            str(match.get("article_number", "")),
        )
    )
    if preferred:
        requested = [
            match for match in ordered
            if str(match.get("article_number")) in preferred
        ]
        if requested:
            return requested[:limit]
    return ordered[:limit]


class AgentExecutionError(RuntimeError):
    """Raised when an agent invocation fails."""


def mock_agent_call(question: str, agent_name: str) -> Dict[str, Any]:
    """Simulated agent execution honoring the provisional agent contract."""
    if MOCK_ERROR_MARKER in question:
        raise AgentExecutionError("Simulated agent failure (mock test hook).")

    return {
        "agent": agent_name,
        "status": AgentStatus.COMPLETED.value,
        "answer": MOCK_TEST_ANSWER_FR,
        "sources": [],
        "confidence": 0.0,
        "error": None,
    }


def run_simulated_agent(
    state: WorkflowState,
    *,
    agent_name: str,
    node_name: str,
    producer: Callable[[WorkflowState], Dict[str, Any]],
) -> Dict[str, Any]:
    """Shared agent executor with explicit error handling."""
    try:
        result = producer(state)
    except AgentExecutionError as exc:
        entry = ErrorEntry(
            code=ERROR_CODE_AGENT_FAILED,
            message=str(exc),
            node=node_name,
        )
        failed_result = {
            "agent": agent_name,
            "status": AgentStatus.FAILED.value,
            "answer": None,
            "sources": [],
            "confidence": 0.0,
            "error": exc.__class__.__name__,
        }
        return {
            "agent_result": failed_result,
            "errors": [*state.errors, entry],
            "status": WorkflowStatus.FAILED.value,
        }

    return {
        "agent_result": result,
        "status": WorkflowStatus.PROCESSING.value,
    }


def execute_rag_legal_agent(state: WorkflowState) -> Dict[str, Any]:
    """Execute live RAG with Astra retrieval and Groq -> Gemini generation.

    Retrieval is fully delegated to Astra DB: ``$vectorize`` lets Astra embed the
    query server-side. Retrieval therefore remains independent of text-generation
    provider quotas and credentials.
    """
    context_data = getattr(state, "context", None)
    if isinstance(context_data, dict) and context_data.get("use_agentic"):
        try:
            from orchestration.adapters.langflow_client import LangflowClient

            client = LangflowClient()
            if client.api_token:
                response = client.run_legal_agent(
                    question=state.question,
                    session_id=state.session_id,
                )
                answer = (response.get("text") or "").strip()
                if answer:
                    raw = response.get("raw") or {}
                    raw_dict = raw if isinstance(raw, dict) else {}
                    source_values = raw_dict.get("sources", [])
                    if isinstance(source_values, str):
                        source_values = [source_values]
                    sources = [str(source) for source in source_values if source]
                    if not sources:
                        sources = ["Agentic AI — assistant juridique"]
                    confidence_value = raw_dict.get("confidence", 0.75)
                    try:
                        confidence = max(0.0, min(1.0, float(confidence_value)))
                    except (TypeError, ValueError):
                        confidence = 0.75
                    return {
                        "agent": SelectedAgent.LEGAL_AGENT.value,
                        "status": AgentStatus.COMPLETED.value,
                        "answer": answer,
                        "sources": sources,
                        "confidence": confidence,
                        "error": None,
                    }
                logger.warning("Agentic legal workflow returned an empty answer; using local RAG")
            else:
                logger.warning("Agentic legal workflow is not configured with an API token; using local RAG")
        except Exception:
            logger.warning("Agentic legal workflow failed; using local RAG", exc_info=True)

    from orchestration.adapters.astra_client import AstraDBAdapter
    from orchestration.adapters.llm_client import LLMAdapter

    astra = AstraDBAdapter()
    llm = LLMAdapter()

    # 1. Wider server-side retrieval, scoped to a recognized law and augmented
    # with exact metadata lookups for cited or topic-implied article numbers.
    law_filter, preferred_articles = detect_legal_retrieval_scope(state.question)
    matches = astra.search_legal_articles(
        query_text=state.question,
        filter_dict=law_filter,
        article_numbers=preferred_articles,
        vector_limit=12,
        metadata_limit=100,
    )
    matches = select_legal_evidence(matches, preferred_articles, limit=6)

    if not matches:
        return {
            "agent": SelectedAgent.LEGAL_AGENT.value,
            "status": "degraded",
            "answer": None,
            "sources": [],
            "confidence": 0.0,
            "requires_human_review": True,
            "abstention_detected": True,
            "error": None,
        }

    def _article_content(match: Dict[str, Any]) -> str:
        # The ingested corpus stores the article body under ``source_contenu``.
        return match.get("source_contenu") or match.get("content") or ""

    # Format retrieved sources and the grounding context.
    sources = [
        f"{m.get('law_name', 'القانون المغربي')} - {m.get('article_number', 'مادة')}"
        for m in matches
        if m.get("article_number")
    ]
    context_text = "\n\n".join(
        [
            f"[{m.get('law_name', '')} - {m.get('article_number', '')}]: "
            f"{_article_content(m)}"
            for m in matches
        ]
    )
    similarities = [
        float(m["$similarity"])
        for m in matches
        if isinstance(m.get("$similarity"), (int, float))
    ]
    confidence = (
        round(sum(similarities) / len(similarities), 4)
        if similarities
        else (0.75 if preferred_articles else 0.0)
    )

    # 2. Synthesize from retrieved sources with Groq -> Gemini failover.
    lang_name = "arabe" if state.language == "ar" else "français"
    history_ctx = ""
    if isinstance(getattr(state, "context", None), dict):
        hist = state.context.get("conversation_history")
        if hist:
            history_ctx = f"\n\nHISTORIQUE RÉCENT DES ÉCHANGES (CONVERSATION MULTI-TOURS):\n{hist}"

    system_prompt = (
        f"Tu es AL-MOUSTACHAR, assistant juridique marocain de référence. "
        f"Réponds précisément à la question en {lang_name} en te basant EXCLUSIVEMENT sur les articles juridiques officiels fournis ci-dessous. "
        f"Cite explicitement le numéro des articles et le nom de la loi. Si les textes sont insuffisants, signale-le sans rien inventer.\n\n"
        f"CONTEXTE JURIDIQUE OFFICIEL:\n{context_text}"
        f"{history_ctx}"
    )

    answer = llm.chat_completion(
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": state.question},
        ],
        temperature=0.2,
    )
    answer = str(answer).strip() if answer is not None else ""
    abstention_detected = not sources or is_legal_abstention(answer)
    if abstention_detected:
        confidence = min(confidence, 0.35)

    return {
        "agent": SelectedAgent.LEGAL_AGENT.value,
        "status": "degraded" if abstention_detected else AgentStatus.COMPLETED.value,
        "answer": answer,
        "sources": sources,
        "confidence": confidence,
        "requires_human_review": abstention_detected,
        "abstention_detected": abstention_detected,
        "error": None,
    }


def legal_agent_node(state: WorkflowState) -> Dict[str, Any]:
    """Legal Agent node. Executes live RAG when requested, otherwise standard simulated contract."""
    context_data = getattr(state, "context", None)
    if isinstance(context_data, dict) and context_data.get("use_rag"):
        try:
            res = execute_rag_legal_agent(state)
            return {
                "agent_result": res,
                "sources": res.get("sources", []),
                "confidence": res.get("confidence", 0.0),
                "status": WorkflowStatus.PROCESSING.value,
            }
        except Exception as exc:
            if MOCK_ERROR_MARKER in state.question:
                raise
            # If real RAG fails, record error entry and fallback gracefully
            entry = ErrorEntry(
                code=ERROR_CODE_AGENT_FAILED,
                message=str(exc),
                node=SelectedAgent.LEGAL_AGENT.value,
            )
            return {
                "agent_result": {
                    "agent": SelectedAgent.LEGAL_AGENT.value,
                    "status": AgentStatus.FAILED.value,
                    "answer": None,
                    "sources": [],
                    "confidence": 0.0,
                    "error": str(exc),
                },
                "errors": [*state.errors, entry],
                "status": WorkflowStatus.FAILED.value,
            }

    return run_simulated_agent(
        state,
        agent_name=SelectedAgent.LEGAL_AGENT.value,
        node_name=SelectedAgent.LEGAL_AGENT.value,
        producer=lambda s: mock_agent_call(s.question, agent_name=SelectedAgent.LEGAL_AGENT.value),
    )
