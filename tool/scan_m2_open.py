# -*- coding: utf-8 -*-
"""只读：打印 metro_c2 站台区域的可行走地面网格，辅助找沙发椅落点。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
from plan_round7 import BSP, existing_props, find_floor, solid_at  # noqa: E402

MAP = ROOT / "maps" / "campaign" / "metro_c2.bsp"
bsp = BSP(MAP)
props = existing_props(MAP)


def nearest_prop(x, y, z):
    best = None
    for px, py, pz, model, _cls in props:
        if abs(pz - z) > 180:
            continue
        d = ((px - x) ** 2 + (py - y) ** 2) ** 0.5
        if best is None or d < best[0]:
            best = (d, model)
    return best


print("图例: . 空地 / # 实体 / ? 无地面 / * 已有道具 / S 附近70内有道具")
print("x 从 -3300 到 -1500，y 从 0 到 800")
for y in range(800, -1, -50):
    line = []
    for x in range(-3300, -1499, 50):
        floor = find_floor(bsp, x, y, -300, -760)
        if floor is None:
            line.append("?")
            continue
        fz, mat = floor
        if abs(fz + 670) > 30:
            line.append("?")
            continue
        if solid_at(bsp, x, y, fz + 45):
            line.append("#")
            continue
        near = nearest_prop(x, y, fz)
        if near and near[0] < 70:
            line.append("S")
        elif near and near[0] < 230:
            line.append("*")
        else:
            line.append(".")
    print(f"y={y:4d} " + "".join(line))
print("     " + "".join(str((i // 10) % 10) for i in range(37)))
print("     " + "".join(str(i % 10) for i in range(37)))
print("      x=-3300 步长50")
