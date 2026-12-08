# AL-MOUSTACHAR — LLM BENCHMARK PLAN

**Projet :** AL-MOUSTACHAR — Assistant Juridique Intelligent Marocain  
**Fournisseur unifié :** OpenRouter API  

---

## 1. Modèles évalués pour les tâches juridiques marocaines

| Modèle OpenRouter | Rôle assigné | Force principale | Latence moyenne | Coût / 1M tokens |
|---|---|---|---|---|
| `anthropic/claude-3.5-sonnet` | Legal Synthesizer & Juriste RAG | Raisonnement juridique poussé, respect strict des faits | ~1.5s | $3.00 in / $15.00 out |
| `google/gemini-2.5-flash` | Perception, Router, Vision OCR | Vitesse fulgurante, compréhension multimodale (PDF/scan) | ~0.4s | $0.15 in / $0.60 out |
| `deepseek/deepseek-chat` (v3) | Evaluator / Reflection, Ingestion | Excellent rapport qualité/prix pour la critique et le parsing | ~0.8s | $0.27 in / $1.10 out |
| `meta-llama/llama-3.3-70b-instruct` | Modèle de secours généraliste | Grande robustesse, souveraineté open-weights | ~1.1s | $0.40 in / $0.40 out |

---

## 2. Protocole de benchmarking comparatif

Chaque modèle sera mesuré sur les critères suivants :
1. **Compréhension du jargon juridique marocain** : Vocabulaire spécifique (كفالة, نفقة, طلاق الشقاق, صلح, تذييل بالصيغة التنفيذية).
2. **Capacité de refus (Abstention)** : Taux de succès à reconnaître l'absence de source sans inventer d'article (Score binaire 1 ou 0).
3. **Formatage JSON strict** : Aptitude à retourner des objets conformes au schéma sans balises Markdown résiduelles.
4. **Vitesse et coût par requête** : Mesure de la consommation token réelle sur 100 requêtes consécutives.
