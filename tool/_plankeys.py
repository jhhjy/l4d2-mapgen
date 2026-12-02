import json
p=json.load(open('reports/all_maps_detail_round38_points_20261124.json',encoding='utf-8'))
for k,v in p.items():
 print(k, list(v), 'seed',v.get('seed'),'cam',v.get('camera'),'n',len(v.get('add',[])))
