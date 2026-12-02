import json
d=json.load(open('reports/all_maps_details_final_20261122.json',encoding='utf-8'))
for k in ['maps','generated_at','total_added_props']: print(k, d.get(k))
for k in ['round37','round36','count_audit']:
 print('---',k); print(json.dumps(d.get(k),ensure_ascii=False,indent=1)[:1600])
