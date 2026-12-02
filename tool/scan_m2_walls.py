# -*- coding: utf-8 -*-
"""只读：查询 metro_c2 机位附近的实体墙/柱最近距离与方位。"""
from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
from plan_round7 import BSP, solid_at  # noqa: E402

BSP_PATH = ROOT / "maps" / "campaign" / "metro_c2.bsp"
bsp = BSP(BSP_PATH)
POINTS = [(-2000, 500, -600), (-1860, 430, -600), (-1680, 440, -600), (-2150, 480, -600)]

for x0, y0, z0 in POINTS:
    print(f"\npoint ({x0},{y0},{z0})")
    hits = []
    for r in range(10, 251, 5):
        for deg in range(0, 360, 5):
            a = math.radians(deg)
            x = x0 + r * math.cos(a)
            y = y0 + r * math.sin(a)
            if solid_at(bsp, x, y, z0):
                hits.append((r, deg, x, y))
                break
    for h in sorted(hits)[:8]:
        print(f"  r={h[0]:3d} dir={h[1]:3d} ({h[2]:.0f},{h[3]:.0f})")
    # 每个方向最近实体距离按 45 度分组
    for base in range(0, 360, 45):
        best = None
        for r in range(10, 251, 5):
            for off in range(-22, 23, 2):
                a = math.radians(base + off)
                x = x0 + r * math.cos(a)
                y = y0 + r * math.sin(a)
                if solid_at(bsp, x, y, z0):
                    best = r
                    break
            if best:
                break
        print(f"  sector {base:3d}: {best if best else '>250'}")
