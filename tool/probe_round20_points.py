# -*- coding: utf-8 -*-
"""只读：查询第二十批四个候选点的精确地面高度与贴地 z。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from plan_round7 import ROOT, BSP, find_floor, model_hull  # noqa: E402

POINTS = [
    ("metro_c1", -1130, -1570, -760, "models/props_interiors/chairlobby01.mdl"),
    ("metro_c2", -2210, 350, -664, "models/props_street/trashbin01.mdl"),
    ("metro_c3", -2300, 380, -664, "models/props_unique/airport/luggage3.mdl"),
    ("maze_alone", 2100, 2250, 0, "models/props_urban/shopping_cart001.mdl"),
]

for map_name, x, y, zref, model in POINTS:
    bsp_dir = "" if map_name == "maze_alone" else "campaign"
    bsp = BSP(ROOT / "maps" / bsp_dir / f"{map_name}.bsp")
    floor = find_floor(bsp, x, y, zref + 900, zref)
    hmin, _hmax = model_hull(model)
    if floor is None:
        print(map_name, x, y, "NO FLOOR")
        continue
    z_model = round(floor[0] - hmin[2] + 0.5, 3)
    print(map_name, x, y, "floor", floor, "z_model", z_model)
