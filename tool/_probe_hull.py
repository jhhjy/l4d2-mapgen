import json
p=json.load(open('reports/all_maps_detail_round38_candidates_20261124.json',encoding='utf-8'))
for k,v in p.items():
    if 'metro_c2:m2_detail' in k and ('bag' in k or 'queue' in k or 'coffee' in k):
        print(k, 'hull',v['hull_min'],v['hull_max'])
        for c in v['top'][:2]:
            print('   ', {kk:c[kk] for kk in ('x','y','z','floor_z','los','offset') if kk in c})
