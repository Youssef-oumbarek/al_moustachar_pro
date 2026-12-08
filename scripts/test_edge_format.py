import json

f1 = r"C:/Users/youss/.gemini/antigravity/brain/b119cbf4-fdce-4568-9720-a202c4237d4e/.user_uploaded/media_1795279211223_5083c807.json"
with open(f1, "r", encoding="utf-8") as f:
    d1 = json.load(f)

real_edge = d1["data"]["edges"][0]
s_h = real_edge["data"]["sourceHandle"]
t_h = real_edge["data"]["targetHandle"]

def make_handle_str(d):
    return json.dumps(d, separators=(",", ":")).replace('"', 'œ')

sh_str = make_handle_str(s_h)
th_str = make_handle_str(t_h)

print("sourceHandle matches:", sh_str == real_edge["sourceHandle"])
print("targetHandle matches:", th_str == real_edge["targetHandle"])
cid = f"xy-edge__{real_edge['source']}{sh_str}-{real_edge['target']}{th_str}"
print("ID matches:", cid == real_edge["id"])
