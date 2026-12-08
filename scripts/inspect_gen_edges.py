import json

with open("agents/legal_agent/flow.json", "r", encoding="utf-8") as f:
    gen = json.load(f)

for i, e in enumerate(gen["data"]["edges"]):
    sh = e["data"]["sourceHandle"]
    th = e["data"]["targetHandle"]
    print(f"Edge {i}: {e['source']} -> {e['target']}")
    print(f"  src: {sh['dataType']} | tgt: in={th['inputTypes']}, type={th['type']}")
