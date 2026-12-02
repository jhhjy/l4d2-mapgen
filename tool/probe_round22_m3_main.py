# -*- coding: utf-8 -*-
"""m3 饮水台主站台候选复检（y>=320）。"""
import math
from plan_round7 import ROOT, BSP, existing_props, find_floor, fov_ok, line_of_sight, model_hull, solid_at
M='models/props_interiors/drinking_fountain.mdl'; Y=50
p=ROOT/'maps'/'campaign'/'metro_c3.bsp'; bsp=BSP(p); props=[q for q in existing_props(p) if q[3] != M]
hmin,hmax=model_hull(M)
def half(yaw):
    t=math.radians(yaw); c,s=abs(math.cos(t)),abs(math.sin(t))
    hx=max(abs(hmin[0]),abs(hmax[0])); hy=max(abs(hmin[1]),abs(hmax[1]))
    return hx*c+hy*s, hx*s+hy*c
hx,hy=half(Y)
for x,y in [(-2200,320),(-2180,320),(-2220,330),(-2180,330),(-2200,340),(-2160,330),(-2240,330),(-2200,350)]:
    fl=find_floor(bsp,x,y,-610+900,-672)
    if not fl: print(f"({x},{y}) NOFLOOR"); continue
    fz,mat=fl
    if abs(fz+672)>10: print(f"({x},{y}) floor={fz:.0f} {mat} SKIP"); continue
    z=fz-hmin[2]+0.5
    bad=sum(1 for sx in (-1,0,1) for sy in (-1,0,1) for hh in (4,20,34) if solid_at(bsp,x+sx*hx,y+sy*hy,z+hh))
    near=min(((math.hypot(px-x,py-y),pm) for px,py,pz,pm,pc in props if abs(pz-fz)<160), default=None)
    tgt=(x,y,z+18)
    for label,cy in [("228",228),("235",235),("240",240)]:
        los=line_of_sight(bsp,(-2050,470,-610),tgt); fv=fov_ok((-2050,470,-610),cy,tgt)
        print(f"({x},{y}) fz={fz:.0f} bad={bad} near={near[0]:.0f} {near[1]} yaw{label}:los={los},fov={fv},d={math.dist((-2050,470,-610),tgt):.0f}")
    print()
