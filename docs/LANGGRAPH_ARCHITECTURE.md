# AL-MOUSTACHAR — LANGGRAPH ORCHESTRATION ARCHITECTURE

**Projet :** AL-MOUSTACHAR — Assistant Juridique Intelligent Marocain  
**Version :** 1.0  
**Responsable :** Youssef Oumbarek (LangGraph Engineer & Tech Lead)  

---

## 1. Topologie du StateGraph principal

Le workflow principal orchestre l'acheminement, l'évaluation et la fiabilisation des réponses :

```mermaid
flowchart TD
    Start([START]) --> AnalyzeNode["analyze_node (Perception)"]
    AnalyzeNode --> RouteNode["route_node (Supervisor / Router)"]
    
    RouteNode -->|legal_question| LegalAgentBranch["legal_agent_node"]
    RouteNode -->|document_analysis| DocumentAgentBranch["document_agent_node"]
    RouteNode -->|inheritance_calculation| InheritanceBranch["inheritance_node"]
    RouteNode -->|unknown| FallbackBranch["fallback_node"]
    
    LegalAgentBranch --> ValidateNode["validate_node (Observation)"]
    DocumentAgentBranch --> ValidateNode
    InheritanceBranch --> ValidateNode
    FallbackBranch --> ValidateNode
    
    ValidateNode --> ReflectionDecision{"Qualité & Sources ?"}
    
    ReflectionDecision -->|Sources présentes & Validé| FinalizeNode["finalize_node"]
    ReflectionDecision -->|Sans source| AbstainNode["explicit_abstention_node"]
    ReflectionDecision -->|Incertitude & itérations < 3| ReflectionNode["reflection_retry_node"]
    ReflectionDecision -->|Demande sensible| HITLNode["hitl_interrupt_node"]
    
    ReflectionNode --> RouteNode
    HITLNode -->|Approbation juriste| FinalizeNode
    HITLNode -->|Rejet juriste| FallbackBranch
    AbstainNode --> FinalizeNode
    FinalizeNode --> End([END])
```

---

## 2. Définition des nœuds d'orchestration

### 2.1 `analyze_node` (Perception)
- Valide la présence et la non-vacuité de la question.
- Détecte la langue (`ar` si script arabe présent, sinon `fr`).
- Détecte l'intention préliminaire (`legal_question`, `document_analysis`, `inheritance_calculation`, `unknown`).

### 2.2 `route_node` (Décision / Superviseur)
- Décision de routage déterministe centralisée via `select_node_for_intent`.
- Enregistre l'agent sélectionné dans `state.selected_agent`.
- Refuse tout intent inconnu en le dirigeant vers `fallback`.

### 2.3 Nœuds d'Agents Métier (`legal_agent_node`, `document_agent_node`, etc.)
- Invoquent le service correspondant (workflow Langflow ou moteur Python spécialisé).
- Encapsulent l'exécution dans un bloc `try/except` résilient : aucune exception non interceptée ne peut crasher le StateGraph.

### 2.4 `validate_node` (Observation & Garde-fous)
- Applique les règles de contrôle qualité F-03 / F-04 :
  - Si l'agent a échoué : propage `WorkflowStatus.FAILED`.
  - Si la réponse n'a aucune source vérifiable : bascule vers l'abstention formelle bilingue.
  - Si des sources sont présentes : autorise la finalisation.

### 2.5 `hitl_node` (Human-in-the-Loop)
- Met le graphe en suspension (`WorkflowStatus.NEEDS_REVIEW`).
- Consigne la demande dans la collection `hitl_reviews` sur Astra DB.
- Attend la reprise après soumission de la décision d'un juriste habilité (`approved` | `rejected`).

---

## 3. Schéma de l'état partagé (`WorkflowState`)

L'état partagé est défini dans [orchestration/state.py](file:///c:/Users/youss/OneDrive/Bureau/Projet_fin_formation/orchestration/state.py) :

```python
class WorkflowState(BaseModel):
    question: str
    language: Optional[LanguageCode] = None
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    intent: Optional[IntentType] = None
    selected_agent: Optional[SelectedAgent] = None
    agent_result: Optional[Dict[str, Any]] = None
    sources: List[SourceReference] = Field(default_factory=list)
    confidence: Optional[float] = None
    requires_human_review: bool = False
    final_answer: Optional[str] = None
    errors: List[ErrorEntry] = Field(default_factory=list)
    iteration_count: int = Field(default=0, ge=0, le=5)
    status: WorkflowStatus = WorkflowStatus.PROCESSING
    hitl_decision: HITLDecision = HITLDecision.NOT_REQUIRED
```
