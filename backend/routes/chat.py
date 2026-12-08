"""Chat and legal consultation endpoints for AL-MOUSTACHAR."""

import uuid
import logging
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status as http_status
from pydantic import BaseModel, Field

from backend.auth import TokenData, get_current_user
from orchestration.nodes.analyze import detect_language, detect_intent
from orchestration.nodes.legal import execute_rag_legal_agent, is_legal_abstention
from orchestration.nodes.fallback import fallback_node
from orchestration.nodes.reflection import reflection_node
from orchestration.state import WorkflowState, WorkflowStatus
from orchestration.adapters.astra_client import AstraDBAdapter

router = APIRouter(prefix="/chat", tags=["Consultation Juridique"])
logger = logging.getLogger(__name__)


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=2, description="Question juridique en arabe ou français.")
    session_id: Optional[str] = Field(None, description="Identifiant unique de la session.")
    language: Optional[str] = Field(None, description="Code langue ('ar' ou 'fr').")
    use_rag: bool = Field(True, description="Activer la recherche vectorielle Astra DB.")


class SourceItem(BaseModel):
    law_name: str
    article_reference: str
    content: Optional[str] = None


class ChatResponse(BaseModel):
    session_id: str
    language: str
    intent: str
    selected_agent: str
    status: str
    final_answer: str
    sources: List[str]
    confidence: float
    requires_human_review: bool
    suggested_action: Optional[str] = None
    suggested_action_label: Optional[str] = None


class StateWithContext(WorkflowState):
    context: dict = {}


def determine_agentic_action(question: str, language: str, confidence: float) -> tuple[Optional[str], Optional[str]]:
    """Determine smart judicial next-step escalation for citizen based on query context."""
    q_lower = question.lower()
    is_ar = language == "ar"

    # 1. Action: Inheritance calculation
    if any(k in q_lower for k in ["ارث", "إرث", "ميراث", "تركة", "أنصبة", "عول", "رد", "حجب", "héritage", "succession", "fard"]):
        return (
            "inheritance",
            "حساب الأنصبة الشرعية وتصفية التركة" if is_ar else "Calculer la répartition d'héritage"
        )

    # 2. Action: Mediation & amicable settlement (Loi 95-17)
    if any(k in q_lower for k in ["صلح", "وساطة", "تحكيم", "تسوية ودية", "تراضي", "اتفاق صلح", "médiation", "arbitrage", "concili", "amiable"]):
        return (
            "mediation",
            "عرض النزاع على الوساطة والصلح (قانون 95-17)" if is_ar else "Saisir un Médiateur / Règlement Amiable"
        )

    # 3. Action: Case tracking / Mahakim
    if any(k in q_lower for k in ["رقم الملف", "جلسة", "تتبع", "منطوق الحكم", "مآل القضية", "numéro de dossier", "suivi de dossier", "audience"]):
        return (
            "case_tracking",
            "تتبع مسار الملف القضائي وجدول الجلسات" if is_ar else "Consulter le suivi de dossier au greffe"
        )

    # 4. Action: E-Filing (lawsuit, claim, compensation, breach)
    if any(k in q_lower for k in ["مقال", "دعوى", "شكاية", "إنذار", "طرد تعسفي", "أداء كراء", "تعويض", "requête", "assignation", "plainte", "expulsion", "licenciement"]):
        return (
            "efiling",
            "إعداد وإيداع مقال قضائي رسمي (E-Filing)" if is_ar else "Préparer une requête judiciaire (E-Filing)"
        )

    # 5. Low confidence or representation
    if confidence < 0.70:
        return (
            "case_workspaces",
            "استشارة محامٍ بهيئة الدفاع ومتابعة الملف" if is_ar else "Consulter un avocat référent du dossier"
        )

    return (None, None)


@router.post("", response_model=ChatResponse)
def handle_chat_message(
    req: ChatRequest,
    current_user: TokenData = Depends(get_current_user),
):
    """Process citizen legal query through LangGraph orchestration & Astra DB."""
    session_id = req.session_id or str(uuid.uuid4())
    # Shared providers must never merge memory for two authenticated accounts.
    provider_session = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{current_user.user_id}:{session_id}")) if current_user.user_id != "anonymous" else str(uuid.uuid4())
    lang_obj = detect_language(req.question)
    lang = req.language or (lang_obj.value if hasattr(lang_obj, "value") else str(lang_obj))
    intent_val = detect_intent(req.question)
    intent = intent_val.value if hasattr(intent_val, "value") else str(intent_val)

    # Orchestration routing
    if intent == "legal_question":
        # Multi-turn context retrieval
        history_snippets: list[str] = []
        try:
            astra = AstraDBAdapter()
            col_messages = astra.get_collection("chat_messages")
            recent_docs = col_messages.find({"session_id": session_id, "user_id": current_user.user_id}, limit=3) if current_user.user_id != "anonymous" else ()
            for doc in recent_docs:
                q = doc.get("question", "")
                a = doc.get("answer", "")
                if q and a:
                    history_snippets.append(f"Q: {q}\nR: {a[:250]}")
        except Exception:
            pass

        conv_history = "\n---\n".join(history_snippets) if history_snippets else ""

        state = StateWithContext(
            question=req.question,
            language=lang,
            session_id=provider_session,
            context={
                "use_rag": req.use_rag,
                # The legal answer is produced locally from Astra evidence by
                # the configured Groq -> Gemini provider chain.
                "use_agentic": False,
                "conversation_history": conv_history,
            },
        )
        try:
            res = execute_rag_legal_agent(state)
        except Exception as exc:
            # Keep provider details in server logs, but never expose them to the
            # caller or turn a failed provider call into a fabricated answer.
            logger.exception(
                "Legal chat RAG failed (session_id=%s, language=%s)",
                session_id,
                lang,
            )
            detail = (
                "الخدمة القانونية غير متاحة مؤقتاً. لم تتم معالجة سؤالك؛ يرجى إعادة المحاولة لاحقاً."
                if lang == "ar"
                else "Le service juridique est temporairement indisponible. Votre question n'a pas été traitée ; veuillez réessayer plus tard."
            )
            raise HTTPException(
                status_code=http_status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=detail,
            ) from exc

        selected_agent = "legal_agent"
        final_answer = (res.get("answer") or "").strip()
        sources = res.get("sources", [])
        try:
            confidence = max(0.0, min(1.0, float(res.get("confidence", 0.0) or 0.0)))
        except (TypeError, ValueError):
            confidence = 0.0
        requires_review = confidence < 0.6
        response_status = "completed"
        if not final_answer:
            response_status = "no_evidence"
            final_answer = (
                "لم أعثر على نص قانوني ذي صلة كافٍ للإجابة عن سؤالك. يرجى إعادة صياغته أو استشارة مختص."
                if lang == "ar"
                else "Je n'ai pas trouvé de texte juridique pertinent suffisant pour répondre. Reformulez votre question ou consultez un professionnel."
            )
        abstention_detected = not sources or is_legal_abstention(final_answer)
        if abstention_detected:
            confidence = min(confidence, 0.35)
            requires_review = True
            response_status = "degraded"

        if response_status == "completed" or abstention_detected:
            review_state = StateWithContext(
                question=req.question,
                language=lang,
                session_id=provider_session,
                context={
                    "use_agentic_reflection": not abstention_detected,
                    "candidate_answer": final_answer,
                    "candidate_sources": sources,
                    "candidate_confidence": confidence,
                },
            )
            review = reflection_node(review_state)
            if abstention_detected:
                try:
                    confidence = min(confidence, float(review.get("confidence", 0.35)))
                except (TypeError, ValueError):
                    confidence = min(confidence, 0.35)
                requires_review = True
                response_status = "degraded"
            else:
                requires_review = requires_review or bool(
                    review.get("agentic_requires_human_review", False)
                ) or review.get("status") == WorkflowStatus.NEEDS_REVIEW.value
                if requires_review:
                    response_status = WorkflowStatus.NEEDS_REVIEW.value
    else:
        # Fallback or general guardrail
        state = StateWithContext(
            question=req.question,
            language=lang,
            session_id=provider_session,
            context={"use_agentic": True},
        )
        res = fallback_node(state)
        selected_agent = "fallback_agent"
        final_answer = res["agent_result"]["answer"]
        sources = []
        confidence = 0.0
        requires_review = False
        response_status = "completed"

    sugg_action, sugg_label = determine_agentic_action(req.question, lang, confidence)

    # Asynchronously / gracefully log message in Astra DB
    try:
        astra = AstraDBAdapter()
        col_messages = astra.get_collection("chat_messages")
        col_messages.insert_one(
            {
                "session_id": session_id,
                "user_id": current_user.user_id,
                "question": req.question,
                "language": lang,
                "intent": intent,
                "selected_agent": selected_agent,
                "answer": final_answer,
                "sources": sources,
                "confidence": confidence,
            }
        )
    except Exception:
        # DB logging failure should never crash user-facing chat
        logger.warning(
            "Unable to persist legal chat message (session_id=%s)",
            session_id,
            exc_info=True,
        )

    return ChatResponse(
        session_id=session_id,
        language=lang,
        intent=intent,
        selected_agent=selected_agent,
        status=response_status,
        final_answer=final_answer,
        sources=sources,
        confidence=confidence,
        requires_human_review=requires_review,
        suggested_action=sugg_action,
        suggested_action_label=sugg_label,
    )
