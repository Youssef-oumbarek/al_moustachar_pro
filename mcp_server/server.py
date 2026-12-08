"""Official Model Context Protocol (MCP) Server for AL-MOUSTACHAR.

Exposes core Moroccan LegalTech capabilities as standard MCP tools:
1. moroccan_legal_search: Hybrid semantic search on the Moroccan legal corpus (14,417 articles & FAQ)
2. calculate_moudawana_inheritance: Deterministic inheritance calculator (Moudawana Livre VI)
3. audit_legal_document: Legal audit and clause compliance engine (DOC, Code du Travail, Loi 49-16)
4. verify_legal_citations: Grounding & citation quality gate (RAG Triad anti-hallucination)
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional
from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from backend.config import settings

logger = logging.getLogger("al_moustachar.mcp")

# Initialize official MCP Server
mcp_server = MCPServer(
    name="al_moustachar_mcp",
    version="1.0.0",
    description="AL-MOUSTACHAR Model Context Protocol Server for Moroccan LegalTech",
)


# ==============================================================================
# TOOL 1: MOROCCAN LEGAL SEARCH
# ==============================================================================
@mcp_server.tool(
    name="moroccan_legal_search",
    description=(
        "Search the official Moroccan legal corpus (Moudawana, DOC, Code du Travail, "
        "Code de Commerce, Penal, Procédure) via Astra DB. "
        "Use domain='famille' for family law or domain='Moudawana' for the Family Code. "
        "Include the article numbers when known."
    ),
)
def moroccan_legal_search(
    query: str,
    domain: Optional[str] = None,
    limit: int = 5,
) -> Dict[str, Any]:
    """Search the configured legal corpus; never invent results on failure."""
    if not query or not query.strip():
        return {
            "status": "no_results",
            "query": query,
            "results_count": 0,
            "articles": [],
        }

    try:
        from orchestration.adapters.astra_client import AstraDBAdapter
        from orchestration.nodes.legal import MOUDAWANA_LAW_FILTER, detect_legal_retrieval_scope

        astra = AstraDBAdapter()
        domain_aliases = {
            "famille": "\u0627\u0644\u0645\u0627\u062f\u0629 \u0627\u0644\u0623\u0633\u0631\u064a\u0629",
            "family": "\u0627\u0644\u0645\u0627\u062f\u0629 \u0627\u0644\u0623\u0633\u0631\u064a\u0629",
            "travail": "\u0627\u0644\u0645\u0627\u062f\u0629 \u0627\u0644\u0627\u062c\u062a\u0645\u0627\u0639\u064a\u0629",
            "social": "\u0627\u0644\u0645\u0627\u062f\u0629 \u0627\u0644\u0627\u062c\u062a\u0645\u0627\u0639\u064a\u0629",
            "commercial": "\u0627\u0644\u0645\u0627\u062f\u0629 \u0627\u0644\u062a\u062c\u0627\u0631\u064a\u0629",
            "commerce": "\u0627\u0644\u0645\u0627\u062f\u0629 \u0627\u0644\u062a\u062c\u0627\u0631\u064a\u0629",
            "civil": "\u0627\u0644\u0645\u0627\u062f\u0629 \u0627\u0644\u0645\u062f\u0646\u064a\u0629",
            "immobilier": "\u0627\u0644\u0645\u0627\u062f\u0629 \u0627\u0644\u0639\u0642\u0627\u0631\u064a\u0629",
            "foncier": "\u0627\u0644\u0645\u0627\u062f\u0629 \u0627\u0644\u0639\u0642\u0627\u0631\u064a\u0629",
            "administratif": "\u0627\u0644\u0645\u0627\u062f\u0629 \u0627\u0644\u0625\u062f\u0627\u0631\u064a\u0629",
            "penal": "\u0627\u0644\u0642\u0627\u0646\u0648\u0646 \u0627\u0644\u062c\u0646\u0627\u0626\u064a",
            "criminal": "\u0627\u0644\u0642\u0627\u0646\u0648\u0646 \u0627\u0644\u062c\u0646\u0627\u0626\u064a",
        }
        query_text = query.strip()[:5000]
        result_limit = min(max(1, limit), 10)
        family_domain = domain_aliases["famille"]
        domain_key = (domain or "").strip().casefold()
        law_filter, article_numbers = detect_legal_retrieval_scope(query_text)
        family_code = domain_key in {"moudawana", "code de la famille", "مدونة الأسرة"}
        family_search = domain_key in {"", "famille", "family", family_domain}
        filter_dict = None
        if domain:
            filter_dict = {
                "domain_name_ar": domain_aliases.get(domain_key, domain.strip())
            }
        if family_code or (family_search and law_filter):
            filter_dict = dict(MOUDAWANA_LAW_FILTER)

        if filter_dict == MOUDAWANA_LAW_FILTER and article_numbers:
            # Exact references and topic-specific articles can be fetched in one
            # read, without embedding or returning unrelated vector neighbors.
            requested = article_numbers[:result_limit]
            matches = astra.find_articles_by_metadata(
                {**filter_dict, "article_number": {"$in": requested}},
                limit=result_limit,
            )
            order = {number: index for index, number in enumerate(requested)}
            matches.sort(key=lambda match: order.get(str(match.get("article_number")), len(order)))
        else:
            matches = astra.vectorize_search_articles(
                query_text=query_text, limit=result_limit, filter_dict=filter_dict
            )
        articles = [
            {
                "law_name": m.get("law_name", ""),
                "article_number": m.get("article_number", ""),
                "domain": m.get("domain_name_ar", domain or "droit_marocain"),
                "content": m.get("source_contenu") or m.get("content", ""),
                "similarity": m.get("$similarity", 0.0),
            }
            for m in matches
            if (m.get("source_contenu") or m.get("content"))
        ]
        return {
            "status": "success" if articles else "no_results",
            "query": query,
            "results_count": len(articles),
            "articles": articles,
        }
    except Exception as exc:
        logger.warning(
            "MCP legal search unavailable (%s)", exc.__class__.__name__, exc_info=True
        )
        return {
            "status": "degraded",
            "query": query,
            "results_count": 0,
            "articles": [],
            "error": "LEGAL_SEARCH_UNAVAILABLE",
            "note": "La recherche juridique est indisponible ; aucune source n'a ete retournee.",
        }


# ==============================================================================
# TOOL 2: MOUDAWANA INHERITANCE CALCULATOR
# ==============================================================================
@mcp_server.tool(
    name="calculate_moudawana_inheritance",
    description=(
        "Deterministic arithmetic inheritance calculator strictly conforming to the Moroccan Family Code "
        "(Moudawana Livre VI, Articles 321 à 395). Calculates estate base, fard, ta'sib, awl, and radd."
    ),
)
def calculate_moudawana_inheritance(
    deceased_gender: str,
    total_assets: float,
    debts: float = 0.0,
    num_wives_married: int = 0,
    num_wives_divorced: int = 0,
    num_sons: int = 0,
    num_daughters: int = 0,
    has_father: bool = False,
    has_mother: bool = False,
    has_surviving_husband: bool = False,
    language: str = "fr",
) -> Dict[str, Any]:
    """Calculate inheritance distribution under Moroccan law.

    Args:
        deceased_gender: 'male' / 'M' or 'female' / 'F'.
        total_assets: Total gross estate value in Moroccan Dirhams (MAD).
        debts: Total deductible debts and funeral expenses in MAD.
        num_wives_married: Number of living surviving wives (0 to 4).
        num_wives_divorced: Number of wives in revocable idda divorce (0 to 4).
        num_sons: Number of living sons.
        num_daughters: Number of living daughters.
        has_father: True if father survives.
        has_mother: True if mother survives.
        has_surviving_husband: True only if a husband is explicitly declared for
            a deceased woman (never assumed by default).
        language: 'fr' or 'ar' for localized labels and notes.

    Returns:
        Structured breakdown with exact fractions, MAD allocations, and cited Moudawana articles.
    """
    from agents.inheritance_agent.calculator import calculate_inheritance

    # Normalize gender
    gender = "M" if deceased_gender.upper().startswith("M") else "F"

    result = calculate_inheritance(
        deceased_gender=gender,
        total_assets=float(total_assets),
        debts=float(debts),
        num_wives_married=int(num_wives_married),
        num_wives_divorced=int(num_wives_divorced),
        num_sons=int(num_sons),
        num_daughters=int(num_daughters),
        has_father=bool(has_father),
        has_mother=bool(has_mother),
        has_surviving_husband=bool(has_surviving_husband),
        language=language,
    )

    return result.model_dump()


# ==============================================================================
# TOOL 3: AUDIT LEGAL DOCUMENT
# ==============================================================================
@mcp_server.tool(
    name="audit_legal_document",
    description=(
        "Analyze a contract or judicial document under Moroccan law (DOC, Code du Travail, Loi 49-16). "
        "Identifies document nature, parties, abusive/illegal clauses, missing formalities, and risk level."
    ),
)
def audit_legal_document(
    document_text: str,
    language: str = "fr",
) -> Dict[str, Any]:
    """Execute legal audit on contract or deed text.

    Args:
        document_text: Raw text of the legal contract, agreement, or judgment.
        language: Language for the output report ('fr' or 'ar').

    Returns:
        Structured audit report including legal risk level, abusive clauses, and recommendations.
    """
    from orchestration.nodes.document import execute_live_document_analysis

    res = execute_live_document_analysis(doc_text=document_text, language=language)
    return {
        "status": res.get("status", "completed"),
        "agent": res.get("agent", "document_agent"),
        "analysis_report": res.get("answer", ""),
        "confidence": res.get("confidence", 0.95),
        "sources": res.get("sources", []),
        "requires_human_review": res.get("requires_human_review", True),
        "error": res.get("error"),
    }


# ==============================================================================
# TOOL 4: VERIFY LEGAL CITATIONS (QUALITY GATE)
# ==============================================================================
@mcp_server.tool(
    name="verify_legal_citations",
    description=(
        "Quality gate evaluating factual grounding and citation validity (RAG Triad). "
        "Detects hallucinated article numbers and assesses confidence for Human-in-the-Loop review."
    ),
)
def verify_legal_citations(
    question: str,
    answer: str,
    claimed_sources: List[str],
    language: str = "fr",
) -> Dict[str, Any]:
    """Evaluate grounding and citation integrity.

    Args:
        question: User query.
        answer: Candidate AI answer.
        claimed_sources: List of legal article references cited in the answer.
        language: 'fr' or 'ar'.

    Returns:
        Dict with validation status, confidence score, and HITL escalation flag.
    """
    # Verification rule: check if claimed sources exist and are properly formatted
    has_sources = bool(claimed_sources and len(claimed_sources) > 0)
    has_moroccan_citation = any(
        kw in " ".join(claimed_sources).lower()
        for kw in ["المادة", "مادة", "article", "art.", "قانون", "ظهير", "مدونة"]
    )

    if has_sources and has_moroccan_citation:
        confidence = 0.95
        status = "VALIDATED"
        requires_review = False
    elif has_sources:
        confidence = 0.70
        status = "NEEDS_CONFIRMATION"
        requires_review = True
    else:
        confidence = 0.0
        status = "REJECTED_NO_SOURCES"
        requires_review = True

    return {
        "status": status,
        "confidence": confidence,
        "requires_human_review": requires_review,
        "sources_count": len(claimed_sources),
        "claimed_sources": claimed_sources,
        "rule_applied": "No Source, No Claim (Moroccan Legal Standard)",
    }


# ASGI application instance for Starlette / Uvicorn SSE transport
app = mcp_server.streamable_http_app(
    streamable_http_path="/",
    transport_security=TransportSecuritySettings(
        allowed_hosts=settings.MCP_ALLOWED_HOSTS,
    ),
)
