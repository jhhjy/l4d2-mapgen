# -*- coding: utf-8 -*-
"""只读：列出 metro_c2 站台东段地面空点及最近道具距离。"""
from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
from plan_round7 import BSP, existing_props, find_floor, solid_at, model_hull  # noqa: E402

MAP = ROOT / "maps" / "campaign" / "metro_c2.bsp"
bsp = BSP(MAP)
props = existing_props(MAP)
hmin, hmax = model_hull("models/props_interiors/sofa_chair01.mdl")
hx = max(abs(hmin[0]), abs(hmax[0]))
hy = max(abs(hmin[1]), abs(hmax[1]))

rows = []
for x in range(-2300, -1550, 25):
    for y in range(350, 601, 25):
        floor = find_floor(bsp, x, y, -300, -760)
        if floor is None or abs(floor[0] + 670) > 30:
            continue
        fz, _mat = floor
        blocked = False
        for sx in (-1, 0, 1):
            for sy in (-1, 0, 1):
                for dz in (4, 10, 20, 30, 38):
                    if solid_at(bsp, x + sx * hx, y + sy * hy, fz + dz):
                        blocked = True
                        break
                if blocked:
                    break
            if blocked:
                break
        if blocked:
            continue
        nearest = None
        for px, py, pz, pm, _cls in props:
            if abs(pz - fz) > 180:
                continue
            dist = math.hypot(px - x, py - y)
            if nearest is None or dist < nearest[0]:
                nearest = (dist, pm)
        if not nearest or nearest[0] < 50:
            continue
        rows.append((nearest[0], x, y, fz, nearest[1]))
rows.sort(key=lambda r: (abs(r[0] - 130), r[0]))
for r in rows[:50]:
    print(f"nearest={r[0]:6.1f} ({r[1]:6d},{r[2]:4d}) floor={r[3]:.1f} {r[4]}")
print(f"total={len(rows)}")
