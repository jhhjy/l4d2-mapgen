import json
p='reports/all_maps_detail_round37_candidates_20261123.json'
d=json.load(open(p,encoding='utf-8'))
print(type(d), list(d)[:5])
print(json.dumps(d,ensure_ascii=False,indent=1)[:3000])
