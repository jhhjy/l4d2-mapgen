import json, pathlib
p=pathlib.Path('reports/all_maps_detail_round38_points_20261124.json')
d=json.loads(p.read_text(encoding='utf-8'))
for e in d['wheat_c1']['add']:
    if e['target']=='wheat_detail_hay2': e['target']='wheat_detail_hay_b'
    if e['target']=='wheat_detail_hay3': e['target']='wheat_detail_hay_c'
p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
print([e['target'] for e in d['wheat_c1']['add']])
