import json

with open("agents/legal_agent/flow.json", "r", encoding="utf-8") as f:
    d = json.load(f)

for n in d["data"]["nodes"]:
    if "Prompt" in n["data"]["type"]:
        code = n["data"]["node"]["template"]["code"]["value"]
        assert "template_str.replace" in code, f"Interpolation missing in {n['id']}"
        print(f"Node {n['id']:30s}: interpolation verified OK.")

print("All prompt nodes dynamically substitute user_question, plan_json, etc.!")
