import json
import glob

for path in sorted(glob.glob("agents/*/flow.json")):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    print("=" * 60)
    print(f"FLOW: {data['name']}")
    print(f"File: {path}")
    print(f"Endpoint: {data.get('endpoint_name')}")
    print(f"Version: {data.get('last_tested_version')}")
    nodes = data["data"]["nodes"]
    edges = data["data"]["edges"]
    print(f"Nodes count: {len(nodes)}")
    for n in nodes:
        dn = n["data"]["node"].get("display_name")
        t = n["data"].get("type")
        nid = n["id"]
        print(f"  [{t:22s}] {nid:32s} -> {dn}")
    print(f"Edges count: {len(edges)}")
    for e in edges:
        s = e["source"]
        t = e["target"]
        sh = e["data"]["sourceHandle"]["name"]
        th = e["data"]["targetHandle"]["fieldName"]
        print(f"  {s:30s} ({sh}) ---> {t:30s} ({th})")
