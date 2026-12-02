# -*- coding: utf-8 -*-
"""m2 x=-2450/y 260..430 的 SOLID 剖面，找北侧墙位置。"""
from plan_round7 import ROOT, BSP, solid_at
p=ROOT/'maps'/'campaign'/'metro_c2.bsp'; bsp=BSP(p)
print("y   z=-650 -630 -610 -590 -570 -550")
for y in range(260, 431, 10):
    row=[]
    for z in (-650,-630,-610,-590,-570,-550):
        row.append('X' if solid_at(bsp,-2450,y,z) else '.')
    print(f"{y:4d}  " + "     ".join(row))
