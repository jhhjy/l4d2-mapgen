import json
p=json.load(open('reports/all_maps_detail_round38_points_20261124.json',encoding='utf-8'))
for k,v in p.items(): print(k, v['vmf'], v['bsp'])
