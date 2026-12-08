import os
import sys

sys.path.insert(0, os.path.abspath("."))
os.environ["DISABLE_MCP_MOUNT"] = "1"

from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

print("=== 1. Health check ===")
res = client.get("/api/v1/health")
print("Status:", res.status_code, "Body:", res.json())

print("\n=== 2. Inheritance Calculation (Book VI Moudawana) ===")
payload_inh = {
    "estate_value": 240000.0,
    "heirs": {
        "wives": 1,
        "sons": 2,
        "daughters": 1
    }
}
res = client.post("/api/v1/inheritance/calculate", json=payload_inh)
print("Status:", res.status_code)
if res.status_code == 200:
    data = res.json()
    print("Base shares (Asl al-Mas'ala):", data.get("base_share"))
    print("Shares count:", len(data.get("shares", [])))
    print("Sample share:", data.get("shares", [])[0] if data.get("shares") else None)
else:
    print("Error:", res.text)

print("\n=== 3. Chat Endpoint (Orchestration & Agentic routing) ===")
# Test French question
res = client.post("/api/v1/chat", json={"question": "Quels sont les droits de la femme divorcée concernant la mout'a ?", "language": "fr"})
print("Status:", res.status_code)
if res.status_code == 200:
    data = res.json()
    print("Intent:", data.get("intent"))
    print("Suggested Action:", data.get("suggested_action"), "| Label:", data.get("suggested_action_label"))
    print("Confidence:", data.get("confidence"))
    print("Answer snippet:", data.get("answer", "")[:150].replace('\n', ' '))
    print("Sources count:", len(data.get("sources", [])))
else:
    print("Error:", res.text)

# Test Arabic question
res = client.post("/api/v1/chat", json={"question": "أريد رفع دعوى طلاق للشقاق وتتبع الملف", "language": "ar"})
print("Status (AR):", res.status_code)
if res.status_code == 200:
    data = res.json()
    print("Suggested Action (AR):", data.get("suggested_action"), "| Label:", data.get("suggested_action_label"))

print("\n=== 4. Document Audit Endpoint ===")
# Text audit
res = client.post("/api/v1/documents/analyze", data={"text": "Contrat de bail commercial pour une durée de 3 ans avec clause résolutoire sans mise en demeure préalable.", "language": "fr"})
print("Status (Doc analyze):", res.status_code)
if res.status_code == 200:
    data = res.json()
    print("Doc type:", data.get("document_type"))
    print("Risk score:", data.get("risk_score"))
    print("Summary snippet:", data.get("summary", "")[:120].replace('\n', ' '))
else:
    print("Error:", res.text)

print("\n=== 5. Jurist Portal HITL Reviews ===")
res = client.get("/api/v1/jurist/reviews")
print("Status (Jurist reviews):", res.status_code)
if res.status_code == 200:
    reviews = res.json()
    print("Pending reviews count:", len(reviews))
