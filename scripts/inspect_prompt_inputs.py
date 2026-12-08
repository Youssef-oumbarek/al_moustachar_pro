import json

f1 = r"C:/Users/youss/.gemini/antigravity/brain/b119cbf4-fdce-4568-9720-a202c4237d4e/.user_uploaded/media_1795279211223_5083c807.json"
with open(f1, "r", encoding="utf-8") as f:
    d1 = json.load(f)

for n in d1["data"]["nodes"]:
    if n["id"] == "PromptTemplate-Planner":
        tmpl = n["data"]["node"]["template"]
        print("Planner input 'question':", tmpl.get("question"))
    elif n["id"] == "PromptTemplate-RetrieverBridge":
        tmpl = n["data"]["node"]["template"]
        print("Bridge inputs:", [k for k in tmpl.keys() if k not in ["_frontend_node_flow_id", "_frontend_node_folder_id", "_type", "code", "template"]])
        for k in ["plan_json", "corpus_text", "user_question"]:
            print(f"Bridge {k}:", tmpl.get(k))
