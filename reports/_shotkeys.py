import json
p=r"D:\L4D2_Work\repo\reports\r517_shotplan_golden_large.json"
d=json.load(open(p,encoding="utf-8-sig"))
print(type(d), len(d) if hasattr(d,"__len__") else "")
if isinstance(d, dict):
    print("keys:", list(d.keys())[:8])
    k=list(d.keys())[0]
    print("sample:", json.dumps(d[k], ensure_ascii=False)[:400])
else:
    print("sample0:", json.dumps(d[0], ensure_ascii=False)[:400])
    print("sample1:", json.dumps(d[1], ensure_ascii=False)[:200])
