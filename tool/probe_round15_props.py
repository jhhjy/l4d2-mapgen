# -*- coding: utf-8 -*-
"""只读：列出海岛三图现有纯视觉道具坐标，用于选营地扩展点。"""
from plan_round7 import existing_props, ROOT

for map_name in ["island_c1", "island_c2", "island_c3", "wheat_c1"]:
    bsp_path = ROOT / "maps" / ("campaign" if map_name != "maze_alone" else "") / f"{map_name}.bsp"
    props = existing_props(bsp_path)
    print(f"\n## {map_name} total={len(props)}")
    for px, py, pz, pm, pc in sorted(props, key=lambda p: (p[3], p[0], p[1])):
        print(f"  {px:9.1f} {py:9.1f} {pz:9.1f}  {pm}  target={pc}")
