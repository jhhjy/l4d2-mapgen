# -*- coding: utf-8 -*-
"""m2 导视牌：低墙南侧候选复检（全高、朝南、南侧机位）。"""
import math
from plan_round7 import ROOT, BSP, existing_props, find_floor, fov_ok, line_of_sight, model_hull, solid_at
M='models/props_mall/mall_directory.mdl'; Y=180
p=ROOT/'maps'/'campaign'/'metro_c2.bsp'; bsp=BSP(p); props=[q for q in existing_props(p) if q[3] != M]
hmin,hmax=model_hull(M)
def half(yaw):
    t=math.radians(yaw); c,s=abs(math.cos(t)),abs(math.sin(t))
    hx=max(abs(hmin[0]),abs(hmax[0])); hy=max(abs(hmin[1]),abs(hmax[1]))
    return hx*c+hy*s, hx*s+hy*c
hx,hy=half(Y)
for x,y in [(-2450,320),(-2450,310),(-2450,300),(-2480,320),(-2420,320),(-2500,320),(-2400,330),(-2480,330),(-2420,330),(-2520,330)]:
    fl=find_floor(bsp,x,y,-610+900,-672)
    if not fl or abs(fl[0]+672)>3: print(f"({x},{y}) floor={fl} SKIP"); continue
    fz,mat=fl; z=fz-hmin[2]+0.5
    bad=sum(1 for sx in (-1,0,1) for sy in (-1,0,1) for hh in (4,20,40,60,78) if solid_at(bsp,x+sx*hx,y+sy*hy,z+hh))
    near=min(((math.hypot(px-x,py-y),pm) for px,py,pz,pm,pc in props if abs(pz-fz)<160), default=None)
    tgt=(x,y,z+40)
    for label,cam,cy in [("S",(-2450,120,-610),90),("E",(-1950,350,-610),180),("SE",(-2350,200,-610),115)]:
        los=line_of_sight(bsp,cam,tgt); fv=fov_ok(cam,cy,tgt)
        print(f"({x},{y}) z={z:.1f} bad={bad} near={near[0]:.0f} {near[1]} {label}:los={los},fov={fv},d={math.dist(cam,tgt):.0f}")
    print()
