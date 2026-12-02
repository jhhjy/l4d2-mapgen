import json
p=json.load(open('reports/all_maps_detail_round38_points_20261124.json',encoding='utf-8'))
p['metro_c2']['add']=[]
json.dump(p,open('reports/all_maps_detail_round38_points_20261124.json','w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('m2 add=',len(p['metro_c2']['add']))
