import json

sample_file = r"C:/Users/youss/.gemini/antigravity/brain/b119cbf4-fdce-4568-9720-a202c4237d4e/.user_uploaded/media_1795279211223_5083c807.json"
with open(sample_file, "r", encoding="utf-8") as f:
    sample = json.load(f)

for i, e in enumerate(sample["data"]["edges"]):
    sh = e["data"]["sourceHandle"]
    th = e["data"]["targetHandle"]
    print(f"Edge {i}: {e['source']} -> {e['target']}")
    print(f"  src: name={sh['name']}, dataType={sh['dataType']}, out={sh['output_types']}")
    print(f"  tgt: field={th['fieldName']}, type={th['type']}, in={th['inputTypes']}")
