# -*- coding: utf-8 -*-
"""只读：探 i1 营地火桶附近的几个点，查地面/最近道具/视线。"""
import math
from plan_round7 import ROOT, BSP, existing_props, find_floor, model_hull, solid_at, line_of_sight

bsp = BSP(ROOT / "maps/campaign/island_c1.bsp")
props = existing_props(ROOT / "maps/campaign/island_c1.bsp")
hmin, _ = model_hull("models/props_junk/barrel_fire.mdl")
cam = (1400, 560, 780)
pts = [(1400, 300), (1350, 340), (1450, 320), (1500, 350), (1300, 350), (1550, 380), (1450, 380), (1400, 380)]
for x, y in pts:
    floor = find_floor(bsp, x, y, 1600, 650)
    if not floor:
        print(x, y, "NO FLOOR")
        continue
    fz, mat = floor
    z = fz - hmin[2] + 0.5
    solid = solid_at(bsp, x, y, z + 4) or solid_at(bsp, x, y, z + 20)
    nearest = min(((math.hypot(px - x, py - y), pm, round(pz, 1)) for px, py, pz, pm, _ in props if abs(pz - fz) <= 160), default=(999, "", 0))
    los = line_of_sight(bsp, cam, (x, y, z + 25))
    print(f"{x} {y} floor={fz:.2f} {mat} z={z:.3f} solid={solid} nearest={nearest[0]:.1f} {nearest[1]} los={los}")
