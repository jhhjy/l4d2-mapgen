import json, collections, os
p='reports/all_maps_details_final_20261122.json'
d=json.load(open(p,encoding='utf-8'))
print(type(d), list(d)[:5])
for k,v in d.items():
    if isinstance(v,dict):
        print(k, list(v)[:6], len(v.get('add',[])) if isinstance(v.get('add'),list) else '')
