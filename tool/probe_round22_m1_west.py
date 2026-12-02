# -*- coding: utf-8 -*-
"""m1 西侧靠墙候选点复检（排除本次新加的 hotelcart 自身）。"""
import math
from plan_round7 import ROOT, BSP, existing_props, find_floor, fov_ok, line_of_sight, model_hull, solid_at
M='models/props_interiors/hotel_cart.mdl'; Y=90
p=ROOT/'maps'/'campaign'/'metro_c1.bsp'; bsp=BSP(p); props=[q for q in existing_props(p) if q[3] != M]
hmin,hmax=model_hull(M)
def half(yaw):
    t=math.radians(yaw); c,s=abs(math.cos(t)),abs(math.sin(t))
    hx=max(abs(hmin[0]),abs(hmax[0])); hy=max(abs(hmin[1]),abs(hmax[1]))
    return hx*c+hy*s, hx*s+hy*c
hx,hy=half(Y)
for x,y in [(-1500,-1000),(-1520,-1000),(-1500,-1030),(-1530,-1020),(-1550,-1000),(-1520,-960),(-1480,-1010),(-1500,-980)]:
    floor=find_floor(bsp,x,y,-610+900,-650)
    if not floor:
        print(f"({x},{y}) NOFLOOR"); continue
    fz,mat=floor
    if abs(fz+672)>10:
        print(f"({x},{y}) floor={fz:.0f} mat={mat} SKIP"); continue
    z=fz-hmin[2]+0.5
    bad=sum(1 for sx in (-1,0,1) for sy in (-1,0,1) for zz in (z+4,z+20) if solid_at(bsp,x+sx*hx,y+sy*hy,zz))
    near=min(((math.hypot(px-x,py-y),pm) for px,py,pz,pm,pc in props if abs(pz-fz)<160), default=None)
    tgt=(x,y,z+20); los=line_of_sight(bsp,(-1570,-1220,-610),tgt); fov=fov_ok((-1570,-1220,-610),33,tgt); cd=math.dist((-1570,-1220,-610),tgt)
    print(f"({x},{y}) fz={fz:.0f} bad={bad} near={near[0]:.0f} {near[1]} los={los} fov={fov} cam={cd:.0f}")
