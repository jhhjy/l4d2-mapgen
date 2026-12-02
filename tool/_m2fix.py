import json
p=json.load(open('reports/all_maps_detail_round38_points_20261124.json',encoding='utf-8'))
cfg=p['metro_c2']
new=[
 ('m2_detail_bagcart2','models/props_interiors/hotel_cart.mdl',-2700,140,-670.5),
 ('m2_detail_bag4','models/props_unique/airport/luggage4.mdl',-2620,80,-670.5),
 ('m2_detail_bag2','models/props_unique/airport/luggage2.mdl',-2620,180,-669.5),
 ('m2_detail_queue1','models/props_unique/airport/line_post.mdl',-2780,60,-669.5),
 ('m2_detail_queue2','models/props_unique/airport/line_post.mdl',-2780,180,-669.5),
 ('m2_detail_coffeecup','models/props_junk/garbage_coffeecup01a_fullsheet.mdl',-2700,220,-665.5),
]
add=[]
for i,(t,m,x,y,z) in enumerate(new):
    add.append({'target':t,'model':m,'x':x,'y':y,'z':z,'yaw':0 if i!=5 else 120,'floor_z':-671.0,'floor_mat':'concrete/concrete_floor_01','los':True,'cam_dist':300})
cfg['add']=add
json.dump({'metro_c2':cfg},open('reports/round38_m2_fix_plan.json','w',encoding='utf-8'),ensure_ascii=False,indent=2)
# 同步回总 plan
json.dump(p,open('reports/all_maps_detail_round38_points_20261124.json','w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('m2 new plan ok')
