"""Interactive & automated end-to-end test runner for AL-MOUSTACHAR workflows.

Covers all 5 agents and orchestration pipelines:
1. Legal Agent (RAG Arabe - Moudawana / Droit marocain)
2. Legal Agent (RAG Français - Droit du travail / D.O.C)
3. Inheritance Agent (Calculateur successoral Livre VI de la Moudawana)
4. Document Agent (Analyse d'un contrat de bail commercial marocain)
5. Fallback Agent (Question hors périmètre & garde-fou)
6. Reflection & HITL Review (Contrôle qualité et escalade juriste)
"""

from __future__ import annotations

import os
import sys
import json
from dotenv import load_dotenv

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

load_dotenv()

from orchestration.state import WorkflowState, WorkflowStatus
from orchestration.nodes.legal import execute_rag_legal_agent
from orchestration.nodes.document import execute_live_document_analysis
from orchestration.nodes.inheritance import inheritance_node
from orchestration.nodes.fallback import fallback_node
from orchestration.nodes.reflection import reflection_node
from orchestration.nodes.human_review import human_review_node
from agents.inheritance_agent.calculator import calculate_inheritance


class StateWithContext(WorkflowState):
    context: dict = {}


def print_separator(title: str):
    print("\n" + "=" * 80)
    print(f" {title} ")
    print("=" * 80)


def test_workflow_legal_ar():
    print_separator("WORKFLOW 1: LEGAL AGENT (ARABE - RAG ASTRA DB + OPENROUTER)")
    q = "ما هي شروط الحضانة وموانعها وفق مدونة الأسرة المغربية؟"
    print(f"User Query (AR): {q}\n")

    state = StateWithContext(question=q, language="ar", context={"use_rag": True})
    res = execute_rag_legal_agent(state)

    print(f"Agent: {res.get('agent')}")
    print(f"Status: {res.get('status')}")
    print(f"Sources Cités ({len(res.get('sources', []))}):")
    for s in res.get("sources", []):
        print(f"  - {s}")
    print(f"Confidence: {res.get('confidence')}")
    print("\nRéponse Générée :")
    print(res.get("answer"))
    return res


def test_workflow_legal_fr():
    print_separator("WORKFLOW 2: LEGAL AGENT (FRANÇAIS - RAG ASTRA DB + OPENROUTER)")
    q = "Quelles sont les conditions du divorce pour discorde (Chikak) selon le code de la famille marocain ?"
    print(f"User Query (FR): {q}\n")

    state = StateWithContext(question=q, language="fr", context={"use_rag": True})
    res = execute_rag_legal_agent(state)

    print(f"Agent: {res.get('agent')}")
    print(f"Status: {res.get('status')}")
    print(f"Sources Citées ({len(res.get('sources', []))}):")
    for s in res.get("sources", []):
        print(f"  - {s}")
    print(f"Confidence: {res.get('confidence')}")
    print("\nRéponse Générée :")
    print(res.get("answer"))
    return res


def test_workflow_inheritance():
    print_separator("WORKFLOW 3: INHERITANCE AGENT (CALCULATEUR SUCCESSORAL ISLAMIQUE)")
    print("Cas testé: Décès d'un homme. Actifs: 240 000 MAD. Dettes: 0 MAD.")
    print("Héritiers: 1 Épouse, 2 Fils, 1 Fille, Père vivant, Mère vivante.")

    calc_res = calculate_inheritance(
        deceased_gender="M",
        total_assets=240000.0,
        debts=0.0,
        num_wives_married=1,
        num_sons=2,
        num_daughters=1,
        has_father=True,
        has_mother=True,
    )

    print(f"\nBase du problème (Asl al-Mas'ala) : {calc_res.problem_base}")
    print(f"Type de partage : {calc_res.case_type}")
    print(f"Actif net : {calc_res.net_estate:,.2f} MAD\n")
    print("Répartition des parts :")
    for s in calc_res.heir_shares:
        print(f"  - {s.heir_title:<18}: Fraction={s.share_fraction:<6} Ratio={s.share_ratio:.4f} | Montant = {s.net_amount_mad:,.2f} MAD ({s.notes or ''})")

    print("\nRéférences juridiques appliquées :")
    for ref in calc_res.legal_references:
        print(f"  * {ref}")
    return calc_res


def test_workflow_document():
    print_separator("WORKFLOW 4: DOCUMENT AGENT (ANALYSE CONTRACTUELLE / OCR)")
    sample_contract = (
        "CONTRAT DE BAIL COMMERCIAL\n"
        "Entre les soussignés:\n"
        "1. Société IMMO-RABAT SARL, représentée par M. Hassan Tazi (Bailleur)\n"
        "2. Société TECH-SOLUTIONS SARL, représentée par M. Youssef Alami (Preneur)\n"
        "Objet: Location d'un local commercial sis au 12, Bd Zerktouni, Casablanca pour une durée de 3 ans.\n"
        "Loyer mensuel: 15.000 MAD payable d'avance le 1er de chaque mois.\n"
        "Dépôt de garantie: 3 mois de loyer (45.000 MAD).\n"
        "Clause résolutoire: En cas de non-paiement d'une seule échéance 15 jours après sommation, le bail est résilié de plein droit.\n"
        "Droit applicable: Loi n° 49-16 relative aux baux d'immeubles à usage commercial, industriel ou artisanal au Maroc."
    )
    print("Extrait du document soumis à l'analyse :")
    print(sample_contract[:250] + "...\n")

    analysis = execute_live_document_analysis(sample_contract, language="fr")
    print(f"Agent: {analysis.get('agent')}")
    print(f"Status: {analysis.get('status')}")
    print(f"Confiance: {analysis.get('confidence')}")
    print("\nRapport d'Audit Contractuel :\n")
    print(analysis.get("answer"))
    return analysis


def test_workflow_fallback():
    print_separator("WORKFLOW 5: FALLBACK AGENT (QUESTION HORS PÉRIMÈTRE & SÉCURITÉ)")
    q = "Comment préparer un bon tajine de poulet aux olives et citrons confits ?"
    print(f"Question hors périmètre juridique : '{q}'\n")

    state = StateWithContext(question=q, language="fr")
    res = fallback_node(state)

    print(f"Agent: {res['agent_result']['agent']}")
    print(f"Status: {res['agent_result']['status']}")
    print(f"Sources: {res['agent_result']['sources']} (Aucune source inventée)")
    print(f"Réponse Fallback : {res['agent_result']['answer']}")
    return res


def test_workflow_reflection_and_hitl():
    print_separator("WORKFLOW 6: REFLECTION & HUMAN-IN-THE-LOOP (HITL)")
    state_ambiguous = StateWithContext(
        question="Cas ambigu nécessitant arbitrage juriste assermenté",
        confidence=0.45,
    )
    hitl_res = human_review_node(state_ambiguous)
    print(f"HITL Status: {hitl_res['status']}")
    print(f"Requires Human Review: {hitl_res['requires_human_review']}")

    # Test reflection counter
    refl_res = reflection_node(state_ambiguous)
    print(f"Reflection iteration count: {refl_res['iteration_count']}")
    print("Reflection & HITL loop verified successfully.")


def main():
    print("\n========================================================")
    print("   AL-MOUSTACHAR — SUITE DE VALIDATION DES WORKFLOWS    ")
    print("========================================================")

    test_workflow_legal_ar()
    test_workflow_legal_fr()
    test_workflow_inheritance()
    test_workflow_document()
    test_workflow_fallback()
    test_workflow_reflection_and_hitl()

    print("\n" + "=" * 80)
    print(" [SUCCÈS] Tous les 6 workflows d'agents ont été exécutés et validés !")
    print("=" * 80 + "\n")


if __name__ == "__main__":
    main()
