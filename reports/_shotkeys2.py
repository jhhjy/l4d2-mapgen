import json
d=json.load(open(r"D:\L4D2_Work\repo\reports\r517_shotplan_golden_large.json",encoding="utf-8-sig"))
c=d["cameras"]
print("cameras:", len(c), type(c))
print(json.dumps(c[0], ensure_ascii=False)[:500])
print(json.dumps(c[8], ensure_ascii=False)[:300])
