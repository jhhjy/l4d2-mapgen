# -*- coding: utf-8 -*-
"""只读：探 i3 营地平台上的野餐桌候选点。"""
import math
from plan_round7 import ROOT, BSP, existing_props, find_floor, model_hull, solid_at

bsp = BSP(ROOT / "maps/campaign/island_c3.bsp")
props = existing_props(ROOT / "maps/campaign/island_c3.bsp")
hmin, _ = model_hull("models/props_interiors/table_picnic.mdl")
pts = [(1850, 1650), (1850, 1700), (1900, 1650), (1900, 1600), (1950, 1600),
       (2000, 1600), (1800, 1650), (1750, 1650), (2000, 1750), (1900, 1850),
       (2000, 1700), (1950, 1700), (1900, 1750), (1950, 1800), (2000, 1800),
       (2100, 1700), (2100, 1800), (1850, 1800), (2200, 1700)]
for x, y in pts:
    floor = find_floor(bsp, x, y, 1800, 800)
    if not floor:
        print(x, y, "NO FLOOR")
        continue
    fz, mat = floor
    z = fz - hmin[2] + 0.5
    solid = solid_at(bsp, x, y, z + 4) or solid_at(bsp, x, y, z + 20)
    near = min(((math.hypot(px - x, py - y), pm, round(pz, 1)) for px, py, pz, pm, _ in props if abs(pz - fz) <= 160), default=(999, "", 0))
    print(f"{x} {y} floor={fz:.2f} {mat} z={z:.3f} solid={solid} nearest={near[0]:.1f} {near[1]}")
