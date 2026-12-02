# -*- coding: utf-8 -*-
"""m3 站台东南区地面高度/SOLID 剖面，找饮水台开敞落点。"""
from plan_round7 import ROOT, BSP, find_floor, solid_at
p=ROOT/'maps'/'campaign'/'metro_c3.bsp'; bsp=BSP(p)
print("x      y    floor  solid@-650 -630 -610 -590")
for x in range(-2300,-2090,20):
    for y in range(180,421,20):
        fl=find_floor(bsp,x,y,-610+900,-666)
        fz=fl[0] if fl else None
        s=''.join('X' if solid_at(bsp,x,y,z) else '.' for z in (-650,-630,-610,-590))
        if fz is not None and abs(fz+666)<20:
            print(f"{x:5d} {y:5d} {fz:7.1f}  {s}")
