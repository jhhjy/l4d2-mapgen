# -*- coding: utf-8 -*-
"""R234 只读：island_c1 出生木甲板的地面材质边界，找码头边缘。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
from plan_round7 import BSP, find_floor, solid_at  # noqa: E402

BSP_PATH = ROOT / "maps/campaign/island_c1.bsp"
bsp = BSP(BSP_PATH)

print("图例 W=island_wood G=island_grass S=solid ?=无地面")
for y in range(-760, -79, 40):
    line = []
    for x in range(2540, 3041, 20):
        f = find_floor(bsp, x, y, 800, 732)
        if f is None:
            line.append("?")
        elif "island_wood" in f[1]:
            line.append("W")
        elif "island_grass" in f[1]:
            line.append("G")
        else:
            line.append(".")
    print(f"y={y:5d} " + "".join(line))
print("       x=2540 step20 -> 3040")
