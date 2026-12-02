import json
p=json.load(open('reports/all_maps_detail_round38_candidates_20261124.json',encoding='utf-8'))
print(type(p), list(p)[:5])
k=next(iter(p)); print(k, type(p[k]), (list(p[k]) if isinstance(p[k],dict) else len(p[k])))
