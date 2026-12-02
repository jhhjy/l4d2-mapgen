# -*- coding: utf-8 -*-
"""只读：检查现有道具脚下 find_floor 是否可读到高度，判断地形是否为位移面。"""
from plan_round7 import BSP, ROOT, existing_props, find_floor

for map_name in ["island_c1", "island_c2", "island_c3", "wheat_c1"]:
    bsp_path = ROOT / "maps" / ("campaign" if map_name != "maze_alone" else "") / f"{map_name}.bsp"
    bsp = BSP(bsp_path)
    props = existing_props(bsp_path)
    print(f"\n## {map_name}")
    for px, py, pz, pm, pc in sorted(props, key=lambda p: (p[3], p[0], p[1])):
        if "gascan" in pm:
            continue
        f = find_floor(bsp, px, py, pz + 300, pz)
        print(f"  {px:8.1f} {py:8.1f} {pz:8.1f} floor={f} {pm.split('/')[-1]}")
