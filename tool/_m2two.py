import json
p=json.load(open('reports/all_maps_detail_round38_points_20261124.json',encoding='utf-8'))
cfg=p['metro_c2']
cfg['add']=[
 {'target':'m2_detail_newspaper2','model':'models/props/cs_militia/newspaperstack01.mdl','x':-2500,'y':230,'z':-670.3,'yaw':30,'floor_z':-671,'floor_mat':'concrete/concrete_floor_01','los':True,'cam_dist':250},
 {'target':'m2_detail_coffeecup2','model':'models/props_junk/garbage_coffeecup01a_fullsheet.mdl','x':-2470,'y':280,'z':-664.5,'yaw':120,'floor_z':-671,'floor_mat':'concrete/concrete_floor_01','los':True,'cam_dist':250},
]
json.dump({'metro_c2':cfg},open('reports/round38_m2_fix_plan.json','w',encoding='utf-8'),ensure_ascii=False,indent=2)
json.dump(p,open('reports/all_maps_detail_round38_points_20261124.json','w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('m2 add 2')
