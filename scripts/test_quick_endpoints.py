import os
import sys
import unittest.mock

sys.path.insert(0, os.path.abspath("."))
os.environ["DISABLE_MCP_MOUNT"] = "1"

from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

# 1. Health
res_health = client.get("/api/v1/health")
print("1. HEALTH:", res_health.status_code, res_health.json())

# 2. Inheritance
res_inh = client.post("/api/v1/inheritance/calculate", json={
    "estate_value": 240000.0,
    "heirs": {"wives": 1, "sons": 2, "daughters": 1}
})
print("2. INHERITANCE:", res_inh.status_code)
if res_inh.status_code == 200:
    d = res_inh.json()
    print("   Total Estate:", d.get("total_estate"), "Base share:", d.get("base_share"))
    print("   Shares:", [(s["heir"], s["share_fraction"], s["amount"]) for s in d.get("shares", [])])

# 3. Jurist Reviews
res_jurist = client.get("/api/v1/jurist/reviews")
print("3. JURIST REVIEWS:", res_jurist.status_code, f"{len(res_jurist.json())} pending reviews")

# 4. Chat with mocked external network (to show logic & agentic actions without 45s socket hang)
with unittest.mock.patch("orchestration.adapters.openrouter_client.OpenRouterAdapter.generate_embedding", return_value=[0.1]*1536), \
     unittest.mock.patch("orchestration.adapters.astra_client.AstraDBAdapter.vector_search", return_value=[{"law_name": "Moudawana", "article_number": "Art. 84", "content": "Mout'a accordée selon la durée du mariage.", "similarity": 0.95}]), \
     unittest.mock.patch("orchestration.adapters.openrouter_client.OpenRouterAdapter.chat_completion", return_value="Selon l'article 84 de la Moudawana, la mout'a est évaluée selon la durée du mariage et la situation de l'époux."):
    res_chat = client.post("/api/v1/chat", json={"question": "Quelle est la règle pour la mout'a lors du divorce ?", "language": "fr"})
    print("4. CHAT (French):", res_chat.status_code)
    if res_chat.status_code == 200:
        c = res_chat.json()
        print("   Intent:", c.get("intent"))
        print("   Suggested Action:", c.get("suggested_action"), "| Label:", c.get("suggested_action_label"))
        print("   Answer:", c.get("answer")[:100])
        print("   Sources:", [s["article"] for s in c.get("sources", [])[:2]])

    res_chat_ar = client.post("/api/v1/chat", json={"question": "أريد اللجوء إلى مسطرة الصلح والوساطة للنزاع التجاري", "language": "ar"})
    print("   CHAT (Arabic mediation intent):", res_chat_ar.status_code)
    if res_chat_ar.status_code == 200:
        car = res_chat_ar.json()
        print("   Intent:", car.get("intent"))
        print("   Suggested Action (AR):", car.get("suggested_action"), "| Label:", car.get("suggested_action_label"))

# 5. Document analysis
with unittest.mock.patch("orchestration.adapters.openrouter_client.OpenRouterAdapter.chat_completion", return_value="Type: Contrat de bail\nRisque: Clause résolutoire automatique sans préavis de 15 jours contraire à l'article 26 de la loi 49-16."):
    res_doc = client.post("/api/v1/documents/analyze", data={"text": "Contrat de bail commercial", "language": "fr"})
    print("5. DOCUMENT ANALYZE:", res_doc.status_code)
    if res_doc.status_code == 200:
        d = res_doc.json()
        print("   Doc type:", d.get("document_type"), "| Risk score:", d.get("risk_score"))
