import json
d=json.load(open('reports/all_maps_details_final_20261122.json',encoding='utf-8'))
print(type(d['maps']), len(d['maps']))
print(json.dumps(d['maps'],ensure_ascii=False)[:600])
for k in ['round37','round36','round35','count_audit','generated_at','total_added_props']:
 print('---',k); print(json.dumps(d.get(k),ensure_ascii=False)[:1200])
