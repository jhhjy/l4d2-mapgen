# -*- coding: utf-8 -*-
"""只读：探测第十五批外围锚点与机位的地面高度/材质/实体占位。"""
from __future__ import annotations

import math
from pathlib import Path

from plan_round7 import BSP, ROOT, existing_props, find_floor, model_hull, solid_at

SITES = [
    # 海岛 c1 西侧油桶点
    ("island_c1", (-3900, 220, 200), [(-3600, 220, 300), (-3550, 0, 300), (-4200, 220, 300)]),
    # 海岛 c2 东侧油桶点
    ("island_c2", (3250, 220, 1300), [(2950, 220, 1400), (3000, 0, 1400), (3550, 220, 1400)]),
    # 海岛 c3 东南油桶点
    ("island_c3", (3020, 3100, 280), [(2720, 3100, 380), (2750, 2850, 380), (3320, 3100, 380)]),
    # 麦田草垛/谷仓附近
    ("wheat_c1", (1700, 2800, 520), [(2000, 2500, 620), (2050, 2800, 620), (1700, 2450, 620)]),
    # 麦田道路旁备选
    ("wheat_c1", (2300, 1000, 520), [(2500, 700, 620), (2050, 1000, 620), (2500, 1300, 620)]),
]

for map_name, anchor, cameras in SITES:
    bsp_path = ROOT / "maps" / ("campaign" if map_name != "maze_alone" else "") / f"{map_name}.bsp"
    bsp = BSP(bsp_path)
    props = existing_props(bsp_path)
    print(f"\n## {map_name} anchor={anchor}")
    floor = find_floor(bsp, anchor[0], anchor[1], anchor[2] + 900, anchor[2] - 300)
    print(f"  anchor floor: {floor}")
    nearest = sorted(
        (math.hypot(px - anchor[0], py - anchor[1]), pm, pz)
        for px, py, pz, pm, _pc in props
        if abs(pz - anchor[2]) < 300
    )[:5]
    for d, pm, pz in nearest:
        print(f"  nearest {d:6.1f}  {pm}  z={pz}")
    for cam in cameras:
        cf = find_floor(bsp, cam[0], cam[1], cam[2] + 900, cam[2] - 500)
        print(f"  cam {cam} floor={cf} solid@+4={solid_at(bsp, cam[0], cam[1], cam[2] + 4)}")
