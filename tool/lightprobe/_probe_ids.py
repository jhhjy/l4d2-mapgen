import json, os
raw = json.load(open(r"D:\L4D2_Work\repo\tool\lightprobe\_r552_panels_raw.json", encoding="utf-8"))
print(type(raw), (list(raw)[:5] if isinstance(raw, dict) else len(raw)))
