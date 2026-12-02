# -*- coding: utf-8 -*-
"""只读：扫描 metro_c1 上层站台候选区域的地面高度分布。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from plan_round7 import ROOT, BSP, find_floor  # noqa: E402

bsp = BSP(ROOT / "maps" / "campaign" / "metro_c1.bsp")
seen = {}
for x in range(-1500, -799, 50):
    for y in range(-1400, -799, 50):
        floor = find_floor(bsp, x, y, 400, -650)
        if floor is None:
            continue
        key = round(floor[0], 1)
        seen.setdefault(key, []).append((x, y, floor[1]))
for z in sorted(seen, reverse=True):
    pts = seen[z]
    print(f"z={z:8.1f} n={len(pts):3d} sample={pts[:5]}")
