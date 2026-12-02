# -*- coding: utf-8 -*-
"""只读：探 i1 营地垃圾桶候选点（按地面高度）。"""
import math

from plan_round7 import ROOT, BSP, existing_props, find_floor, model_hull, solid_at

bsp = BSP(ROOT / "maps/campaign/island_c1.bsp")
props = existing_props(ROOT / "maps/campaign/island_c1.bsp")
hmin, _ = model_hull("models/props_urban/garbage_can002.mdl")
pts = [(1450, 300), (1500, 280), (1520, 250), (1470, 200), (1400, 250),
       (1550, 320), (1500, 180), (1450, 180), (1600, 180), (1620, 300),
       (1380, 300), (1400, 180), (1520, 80), (1600, 80),
       (1500, 60), (1480, 40), (1450, 40), (1550, 40), (1500, 0),
       (1400, 100), (1460, 100), (1540, 100)]
for x, y in pts:
    floor = find_floor(bsp, x, y, 1800, 600)
    if not floor:
        print(x, y, "NO FLOOR")
        continue
    fz, mat = floor
    z = fz - hmin[2] + 0.5
    solid = solid_at(bsp, x, y, z + 4) or solid_at(bsp, x, y, z + 20)
    near = min(((math.hypot(px - x, py - y), pm, round(pz, 1)) for px, py, pz, pm, _ in props if abs(pz - fz) <= 160), default=(999, "", 0))
    print(f"{x} {y} floor={fz:.2f} {mat} z={z:.3f} solid={solid} nearest={near[0]:.1f} {near[1]}")
