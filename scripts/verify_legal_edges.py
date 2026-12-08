import json

sample_file = r"C:/Users/youss/.gemini/antigravity/brain/b119cbf4-fdce-4568-9720-a202c4237d4e/.user_uploaded/media_1795279211223_5083c807.json"
with open(sample_file, "r", encoding="utf-8") as f:
    sample = json.load(f)

with open("agents/legal_agent/flow.json", "r", encoding="utf-8") as f:
    gen = json.load(f)

s_e6 = sample["data"]["edges"][6]
g_e6 = gen["data"]["edges"][6]

print("Sample Edge 6 ID:", s_e6["id"])
print("Gen    Edge 6 ID:", g_e6["id"])
print("Match ID?:", s_e6["id"] == g_e6["id"])
print("Match sourceHandle?:", s_e6["sourceHandle"] == g_e6["sourceHandle"])
print("Match targetHandle?:", s_e6["targetHandle"] == g_e6["targetHandle"])

print("\n--- Summary of all 16 edges in legal_agent/flow.json ---")
for i, ge in enumerate(gen["data"]["edges"]):
    sh = ge["data"]["sourceHandle"]
    th = ge["data"]["targetHandle"]
    print(f"Edge {i:2d}: {ge['source']:30s} ({sh['dataType']:19s}:{sh['name']}) -> {ge['target']:30s} ({th['fieldName']}: in={th['inputTypes']}, type={th['type']})")
