import json

sample_file = r"C:/Users/youss/.gemini/antigravity/brain/b119cbf4-fdce-4568-9720-a202c4237d4e/.user_uploaded/media_1795279211223_5083c807.json"
with open(sample_file, "r", encoding="utf-8") as f:
    sample = json.load(f)

nodes_dict = {n["id"]: n for n in sample["data"]["nodes"]}

def auto_make_edge(nodes, source_id, target_id, source_handle_name, target_field_name):
    source_node = nodes[source_id]
    target_node = nodes[target_id]
    
    src_data_type = source_node["data"]["type"]
    outputs = source_node["data"]["node"].get("outputs", [])
    out_types = ["Message"]
    for o in outputs:
        if o.get("name") == source_handle_name:
            out_types = o.get("types", ["Message"])
            break
            
    tgt_field = target_node["data"]["node"]["template"].get(target_field_name, {})
    in_types = tgt_field.get("input_types", ["Message"])
    field_type = tgt_field.get("type", "str")
    
    source_h = {
        "dataType": src_data_type,
        "id": source_id,
        "name": source_handle_name,
        "output_types": out_types,
    }
    target_h = {
        "fieldName": target_field_name,
        "id": target_id,
        "inputTypes": in_types,
        "type": field_type,
    }
    
    sh_str = json.dumps(source_h, separators=(",", ":")).replace('"', "œ")
    th_str = json.dumps(target_h, separators=(",", ":")).replace('"', "œ")
    edge_id = f"xy-edge__{source_id}{sh_str}-{target_id}{th_str}"
    
    return {
        "animated": False,
        "className": "",
        "data": {
            "sourceHandle": source_h,
            "targetHandle": target_h,
        },
        "id": edge_id,
        "selected": False,
        "source": source_id,
        "sourceHandle": sh_str,
        "target": target_id,
        "targetHandle": th_str,
    }

# Test against all 16 sample edges
all_match = True
for i, real_e in enumerate(sample["data"]["edges"]):
    sh_name = real_e["data"]["sourceHandle"]["name"]
    th_field = real_e["data"]["targetHandle"]["fieldName"]
    computed_e = auto_make_edge(nodes_dict, real_e["source"], real_e["target"], sh_name, th_field)
    
    if computed_e["id"] != real_e["id"]:
        print(f"Edge {i} mismatch!")
        print("  Real:    ", real_e["id"])
        print("  Computed:", computed_e["id"])
        all_match = False

print("All 16 edges match sample 100% perfectly:", all_match)
