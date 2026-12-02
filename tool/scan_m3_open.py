# -*- coding: utf-8 -*-
"""只读：打印 metro_c3 站台区域地面与柱体网格，辅助选矮桌落点。"""
from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
from plan_round7 import BSP, existing_props, find_floor, solid_at  # noqa: E402

MAP = ROOT / "maps" / "campaign" / "metro_c3.bsp"
bsp = BSP(MAP)
props = existing_props(MAP)

print("图例: . 空 / # 实体 / ? 无地面 / * 已有道具 / S 70内有道具")
print("x -2600..-1900, y 150..650")
for y in range(650, 149, -50):
    line = []
    for x in range(-2600, -1899, 50):
        floor = find_floor(bsp, x, y, -300, -760)
        if floor is None or abs(floor[0] + 670) > 35:
            line.append("?")
            continue
        fz, _ = floor
        if solid_at(bsp, x, y, fz + 45):
            line.append("#")
            continue
        near = None
        for px, py, pz, pm, _c in props:
            if abs(pz - fz) > 180:
                continue
            d = math.hypot(px - x, py - y)
            if near is None or d < near:
                near = d
        line.append("S" if near is not None and near < 70 else ("*" if near is not None and near < 230 else "."))
    print(f"y={y:4d} " + "".join(line))
print("      " + "".join(str(i % 10) for i in range(15)))
print("      x -2600 步长50")
