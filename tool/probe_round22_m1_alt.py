# -*- coding: utf-8 -*-
"""m1 行李推车：沿站台边缘的可见候选点复检。"""
import math
from plan_round7 import ROOT, BSP, existing_props, find_floor, fov_ok, line_of_sight, model_hull, solid_at
M='models/props_interiors/hotel_cart.mdl'; Y=90
p=ROOT/'maps'/'campaign'/'metro_c1.bsp'; bsp=BSP(p); props=existing_props(p)
hmin,hmax=model_hull(M)
def half(yaw):
    t=math.radians(yaw); c,s=abs(math.cos(t)),abs(math.sin(t))
    hx=max(abs(hmin[0]),abs(hmax[0])); hy=max(abs(hmin[1]),abs(hmax[1]))
    return hx*c+hy*s, hx*s+hy*c
hx,hy=half(Y)
for x,y in [(-1450,-950),(-1300,-950),(-1240,-1020),(-1200,-1000),(-1250,-980),(-1300,-980),(-1350,-980),(-1400,-1000),(-1350,-1030),(-1250,-1050),(-1200,-1070),(-1550,-1050)]:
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
