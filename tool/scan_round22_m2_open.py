# -*- coding: utf-8 -*-
"""m2 导视牌开敞落点扫描：全高包围盒检查，排除本次已加目录牌自身。"""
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
cands=[]
for x in range(-2900,-2050,20):
    for y in range(100,520,20):
        fl=find_floor(bsp,x,y,-610+900,-672)
        if not fl or abs(fl[0]+672)>3: continue
        fz,mat=fl; z=fz-hmin[2]+0.5
        bad=0
        for sx in (-1,0,1):
            for sy in (-1,0,1):
                for hh in (4,20,40,60,78):
                    if solid_at(bsp,x+sx*hx,y+sy*hy,z+hh): bad+=1
        if bad: continue
        near=min(((math.hypot(px-x,py-y),pm) for px,py,pz,pm,pc in props if abs(pz-fz)<160), default=None)
        if not near or not (70<=near[0]<=230): continue
        tgt=(x,y,z+40); los=line_of_sight(bsp,(-1950,350,-560),tgt); fov=fov_ok((-1950,350,-560),180,tgt)
        if not (los and fov): continue
        cands.append((abs(near[0]-150),x,y,near[0],near[1],math.dist((-1950,350,-560),tgt),mat))
cands.sort()
print(f"candidates={len(cands)}")
for c in cands[:30]:
    print(f"({c[1]},{c[2]}) near={c[3]:.0f} {c[4]} cam={c[5]:.0f} mat={c[6]}")
