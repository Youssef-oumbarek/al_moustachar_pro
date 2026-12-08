"""Document Agent node for AL-MOUSTACHAR orchestration."""

from __future__ import annotations

from typing import Any, Dict
from orchestration.nodes.legal import (
    AgentExecutionError,
    MOCK_ERROR_MARKER,
    mock_agent_call,
    run_simulated_agent,
)
from orchestration.state import SelectedAgent, WorkflowState

MOCK_DOCUMENT_ANSWER_FR = (
    "[RÉPONSE DE TEST FICTIVE — document_agent] Aucun OCR n'a été effectué ; "
    "ceci n'est ni un texte extrait ni un contenu de document authentique."
)


def mock_document_agent_call(state: WorkflowState) -> Dict[str, Any]:
    """Simulated Document Agent (Amal contract). No OCR, no invented content."""
    if MOCK_ERROR_MARKER in state.question:
        raise AgentExecutionError("Simulated document agent failure (mock test hook).")

    result = mock_agent_call(state.question, agent_name="document_agent")
    result.update(
        {
            "answer": MOCK_DOCUMENT_ANSWER_FR,
            "task": "placeholder_analysis",
            "extracted_text": None,
            "analysis": MOCK_DOCUMENT_ANSWER_FR,
            "requires_human_review": False,
        }
    )
    return result


def execute_live_document_analysis(doc_text: str, language: str) -> Dict[str, Any]:
    """Analyze a document only when real legal corpus evidence is available."""
    import logging
    import re

    logger = logging.getLogger(__name__)
    lang = "ar" if language == "ar" else "fr"
    lang_name = "\u0627\u0644\u0639\u0631\u0628\u064a\u0629" if lang == "ar" else "fran\u00e7ais"
    extracted = doc_text[:500] + ("\u2026" if len(doc_text) > 500 else "")

    def abstention(message: str, error: str) -> Dict[str, Any]:
        return {
            "agent": SelectedAgent.DOCUMENT_AGENT.value,
            "status": "degraded",
            "answer": message,
            "analysis": message,
            "extracted_text": extracted,
            "sources": [],
            "confidence": 0.0,
            "requires_human_review": True,
            "error": error,
        }

    normalized_text = doc_text.casefold()
    is_commercial_lease = any(
        term in normalized_text
        for term in (
            "bail commercial", "local commercial", "loi 49-16", "loi 49.16",
            "\u0643\u0631\u0627\u0621 \u062a\u062c\u0627\u0631\u064a",
            "\u0643\u0631\u0627\u0621 \u0627\u0644\u0645\u062d\u0644\u0627\u062a",
        )
    )
    concerns_termination = bool(re.search(
        r"resili|resolut|r\u00e9sili|r\u00e9solu|mise en demeure|impaye|loyer|\u0627\u0644\u0625\u0646\u0630\u0627\u0631|\u0627\u0644\u0634\u0631\u0637 \u0627\u0644\u0641\u0627\u0633\u062e|\u0648\u062c\u064a\u0628\u0629",
        normalized_text,
    ))

    # Retrieve official corpus evidence before asking either model to assess legal risk.
    try:
        from orchestration.adapters.astra_client import AstraDBAdapter

        astra = AstraDBAdapter()
        query_text = doc_text.strip()[:5000]
        domain_filter = None
        if is_commercial_lease and concerns_termination:
            query_text = (
                "Loi 49-16 article 33 condition resolutoire bail commercial "
                "loyers impayes mise en demeure trois mois quinze jours"
            )
            domain_filter = {
                "domain_name_ar": "\u0627\u0644\u0645\u0627\u062f\u0629 \u0627\u0644\u062a\u062c\u0627\u0631\u064a\u0629"
            }
        matches = astra.vectorize_search_articles(
            query_text=query_text, limit=10, filter_dict=domain_filter
        )
        if is_commercial_lease and concerns_termination:
            exact_matches = astra.find_articles_by_metadata(
                {
                    "article_number": "33",
                    "domain_name_ar": "\u0627\u0644\u0645\u0627\u062f\u0629 \u0627\u0644\u062a\u062c\u0627\u0631\u064a\u0629",
                },
                limit=1000,
            )
            matches.extend(exact_matches)
    except Exception as exc:
        logger.warning(
            "Document legal retrieval failed (%s)", exc.__class__.__name__, exc_info=True
        )
        message = (
            "\u062a\u0639\u0630\u0631 \u0627\u0644\u0627\u062a\u0635\u0627\u0644 \u0628\u0645\u062f\u0648\u0646\u0629 \u0627\u0644\u0646\u0635\u0648\u0635 \u0627\u0644\u0642\u0627\u0646\u0648\u0646\u064a\u0629\u061b \u0644\u0645 \u062a\u062a\u0645 \u0627\u0644\u0645\u0635\u0627\u062f\u0642\u0629 \u0639\u0644\u0649 \u0627\u0644\u062a\u062d\u0644\u064a\u0644 \u0627\u0644\u0642\u0627\u0646\u0648\u0646\u064a. \u064a\u0631\u062c\u0649 \u0625\u0639\u0627\u062f\u0629 \u0627\u0644\u0645\u062d\u0627\u0648\u0644\u0629 \u0644\u0627\u062d\u0642\u0627\u064b."
            if lang == "ar"
            else "La recherche dans le corpus juridique est indisponible. L\u2019audit juridique n\u2019a pas \u00e9t\u00e9 valid\u00e9 ; veuillez r\u00e9essayer plus tard."
        )
        return abstention(message, "LEGAL_CORPUS_UNAVAILABLE")

    evidence = [
        match for match in matches
        if (match.get("source_contenu") or match.get("content"))
        and match.get("law_name")
        and match.get("article_number")
    ]
    unique_evidence = {}
    for match in evidence:
        unique_evidence[match.get("_id") or (
            match.get("law_name"), match.get("article_number")
        )] = match
    evidence = list(unique_evidence.values())
    if is_commercial_lease:
        evidence = [
            match for match in evidence
            if "49.16" in str(match.get("law_name", "")).replace("-", ".")
        ]
    if is_commercial_lease and concerns_termination:
        # Article 33 is the corpus provision for the express resolutory clause.
        # Do not treat nearby articles or generic lease material as its substitute.
        evidence = [
            match for match in evidence
            if str(match.get("article_number", "")).strip() == "33"
        ]
    if not evidence:
        message = (
            "\u0644\u0645 \u064a\u064f\u0639\u062b\u0631 \u0639\u0644\u0649 \u0646\u0635 \u0642\u0627\u0646\u0648\u0646\u064a \u0630\u064a \u0635\u0644\u0629 \u0641\u064a \u0627\u0644\u0645\u062f\u0648\u0646\u0629\u061b \u0644\u0630\u0644\u0643 \u0644\u0645 \u0623\u062a\u062d\u0642\u0642 \u0645\u0646 \u0627\u0644\u0628\u0646\u0648\u062f \u0623\u0648 \u0623\u0633\u062a\u0646\u062a\u062c \u0622\u062b\u0627\u0631\u0627\u064b \u0642\u0627\u0646\u0648\u0646\u064a\u0629."
            if lang == "ar"
            else "Aucun texte juridique pertinent n\u2019a \u00e9t\u00e9 retrouv\u00e9 dans le corpus. Je ne peux donc pas valider les clauses ni en d\u00e9duire leurs effets juridiques."
        )
        error_code = (
            "NO_RELEVANT_LEGAL_SOURCE"
            if is_commercial_lease and concerns_termination
            else "NO_LEGAL_SOURCES_FOUND"
        )
        return abstention(message, error_code)

    source_labels = []
    evidence_blocks = []
    similarities = []
    for match in evidence:
        law = str(match.get("law_name") or "Texte juridique marocain")
        article = str(match.get("article_number") or "R\u00e9f\u00e9rence non pr\u00e9cis\u00e9e")
        label = f"{law} - article {article}"
        source_labels.append(label)
        body = str(match.get("source_contenu") or match.get("content") or "")
        evidence_blocks.append(f"[{label}]\n{body}")
        similarity = match.get("$similarity")
        if isinstance(similarity, (int, float)):
            similarities.append(max(0.0, min(1.0, float(similarity))))

    legal_context = "\n\n".join(evidence_blocks)
    grounded_input = (
        "Analyse le document ci-dessous. Les extraits du corpus apres le document sont les seules sources "
        "juridiques autorisees. Distingue les faits du document des conclusions juridiques. Cite chaque "
        "conclusion avec le nom du texte et le numero d\u2019article presents dans les extraits. Si les extraits "
        "ne suffisent pas, indique-le et n\u2019invente aucune regle, reference, delai ou clause corrective. "
        f"Reponds en {lang_name}.\n\nDOCUMENT :\n{doc_text}\n\nSOURCES JURIDIQUES DU CORPUS :\n{legal_context}"
    )

    # Primary synthesis uses the configured Groq -> Gemini chain, grounded in
    # exactly the same retrieved legal passages.
    analysis = ""
    if not analysis:
        try:
            from orchestration.adapters.llm_client import LLMAdapter

            generated = LLMAdapter().chat_completion(
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "Tu aides a lire des documents juridiques marocains. Les extraits de loi fournis sont "
                            "les seules sources autorisees. Ne cree aucune reference, regle ou echeance. Cite les "
                            "articles utilises et signale ce qui n\u2019est pas verifiable dans les extraits."
                        ),
                    },
                    {"role": "user", "content": grounded_input},
                ],
                temperature=0.1,
                max_tokens=1200,
            )
            analysis = generated.strip() if isinstance(generated, str) else ""
        except Exception as exc:
            logger.error(
                "Grounded document synthesis failed (%s)", exc.__class__.__name__, exc_info=True
            )

    # Agentic is a secondary recovery path, and receives the same grounded
    # material. It cannot replace the safe abstention below if it also fails.
    if not analysis:
        try:
            from orchestration.adapters.langflow_client import LangflowClient

            result = LangflowClient().run_document_agent(document_text=grounded_input)
            analysis = (result.get("text") or "").strip()
        except Exception as exc:
            logger.warning(
                "Agentic Document Agent fallback failed (%s)",
                type(exc).__name__,
                exc_info=True,
            )

    if not analysis:
        message = (
            "\u062a\u0639\u0630\u0631 \u0625\u0639\u062f\u0627\u062f \u0627\u0644\u062a\u062d\u0644\u064a\u0644 \u0645\u0624\u0642\u062a\u0627\u064b. \u0639\u064f\u062b\u0631 \u0639\u0644\u0649 \u0645\u0635\u0627\u062f\u0631 \u0642\u0627\u0646\u0648\u0646\u064a\u0629\u060c \u0644\u0643\u0646 \u0644\u0645 \u062a\u062a\u0645 \u0645\u0631\u0627\u062c\u0639\u0629 \u0627\u0644\u0645\u0633\u062a\u0646\u062f."
            if lang == "ar"
            else "Des sources juridiques ont ete trouvees, mais le service n\u2019a pas pu produire l\u2019analyse. Le document n\u2019a pas ete audite."
        )
        return {
            **abstention(message, "ANALYSIS_UNAVAILABLE"),
            "sources": source_labels,
        }

    confidence = round(sum(similarities) / len(similarities), 3) if similarities else 0.5
    return {
        "agent": SelectedAgent.DOCUMENT_AGENT.value,
        "status": "completed",
        "answer": analysis,
        "analysis": analysis,
        "extracted_text": extracted,
        "sources": list(dict.fromkeys(source_labels)),
        "confidence": confidence,
        "requires_human_review": True,
        "error": None,
    }


def document_agent_node(state: WorkflowState) -> Dict[str, Any]:
    """Document Agent node with live analysis when document_text is provided."""
    context_data = getattr(state, "context", None)
    if isinstance(context_data, dict) and context_data.get("document_text"):
        try:
            res = execute_live_document_analysis(
                context_data["document_text"],
                language=state.language or "fr",
            )
            return {
                "agent_result": res,
                "sources": res.get("sources", []),
                "confidence": res.get("confidence", 0.9),
                "status": "processing",
            }
        except Exception as exc:
            import logging

            logging.getLogger(__name__).exception(
                "Document analysis failed (%s)", exc.__class__.__name__
            )
            message = (
                "تعذر تحليل المستند؛ لم تتم مراجعته. يرجى إعادة المحاولة لاحقاً."
                if state.language == "ar"
                else "L’analyse du document a échoué. Il n’a pas été audité ; veuillez réessayer plus tard."
            )
            failed = {
                "agent": SelectedAgent.DOCUMENT_AGENT.value,
                "status": "failed",
                "answer": message,
                "sources": [],
                "confidence": 0.0,
                "requires_human_review": True,
                "error": "DOCUMENT_ANALYSIS_FAILED",
            }
            return {
                "agent_result": failed,
                "sources": [],
                "confidence": 0.0,
                "status": "failed",
            }

    return run_simulated_agent(
        state,
        agent_name=SelectedAgent.DOCUMENT_AGENT.value,
        node_name=SelectedAgent.DOCUMENT_AGENT.value,
        producer=mock_document_agent_call,
    )
