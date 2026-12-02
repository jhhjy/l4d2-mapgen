# -*- coding: utf-8 -*-
"""R234 只读：skyscraper_c1 出生区地面材质与路缘边界。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
from plan_round7 import BSP, find_floor  # noqa: E402

BSP_PATH = ROOT / "maps/campaign/skyscraper_c1.bsp"
bsp = BSP(BSP_PATH)
print("spawn eye about (-1346.2,-1310,657); feet floor ~596")
for y in range(-1500, -1099, 40):
    line = []
    for x in range(-1560, -1139, 20):
        f = find_floor(bsp, x, y, 700, 596)
        if f is None:
            line.append("?")
        else:
            mat = f[1].split("/")[-1]
            line.append(mat[:1].upper() if mat else ".")
    print(f"y={y:5d} " + "".join(line))
print("       x=-1560 step20 -> -1140")
