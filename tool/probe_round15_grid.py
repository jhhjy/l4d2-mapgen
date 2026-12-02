# -*- coding: utf-8 -*-
"""只读：打印第十五批候选区域的地面/水面高度网格，帮助判断陆地与码头。"""
from __future__ import annotations

from plan_round7 import BSP, ROOT, find_floor

SITES = [
    ("island_c1", (-3900, 220), 700, 120),
    ("island_c2", (3250, 220), 900, 150),
    ("island_c3", (3020, 3100), 700, 120),
    ("wheat_c1", (2300, 1000), 900, 150),
]

for map_name, (cx, cy), span, step in SITES:
    bsp_path = ROOT / "maps" / ("campaign" if map_name != "maze_alone" else "") / f"{map_name}.bsp"
    bsp = BSP(bsp_path)
    print(f"\n## {map_name} center=({cx},{cy}) span={span} step={step}")
    n = span // step
    for iy in range(-n, n + 1):
        y = cy + iy * step
        row = []
        for ix in range(-n, n + 1):
            x = cx + ix * step
            f = find_floor(bsp, x, y, 1800, -500)
            if f is None:
                row.append("  .  ")
            else:
                z, mat = f
                if "ocean" in mat:
                    row.append(" ~~~ ")
                elif "water" in mat:
                    row.append(" www ")
                elif "dock" in mat or "wood" in mat:
                    row.append(f"{z:5.0f}")
                else:
                    row.append(f"{z:5.0f}")
        print(" ".join(row))
