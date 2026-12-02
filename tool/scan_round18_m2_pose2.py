# -*- coding: utf-8 -*-
"""用真实 8 角点旋转计算售货机 AABB，搜索不碰墙的 yaw/位置。"""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from plan_round7 import BSP, existing_props, model_hull, solid_at  # noqa: E402

bsp = BSP(Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\metro_c2.bsp"))
props = existing_props(Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\metro_c2.bsp"))
model = "models/props_office/vending_machine01.mdl"
hmin, hmax = model_hull(model)
z = -670.5
ox, oy = -2990, 410


def extents(yaw):
    t = math.radians(yaw)
    c, s = math.cos(t), math.sin(t)
    pts = []
    for x in (hmin[0], hmax[0]):
        for y in (hmin[1], hmax[1]):
            pts.append((x * c - y * s, x * s + y * c))
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), max(xs), min(ys), max(ys)


for yaw in (180, 200, 210, 225, 240, 250, 270):
    minx, maxx, miny, maxy = extents(yaw)
    print(f"-- yaw={yaw} ext=({minx:.1f},{maxx:.1f},{miny:.1f},{maxy:.1f})")
    for dx in range(-40, 41, 10):
        for dy in range(-40, 41, 10):
            x, y = ox + dx, oy + dy
            corners = all(
                not solid_at(bsp, x + cx, y + cy, z + 4)
                and not solid_at(bsp, x + cx, y + cy, z + 20)
                for cx in (minx, maxx) for cy in (miny, maxy)
            )
            center = not solid_at(bsp, x, y, z + 4)
            if not (corners and center):
                continue
            near = min(
                (math.hypot(px - x, py - y), pm)
                for px, py, pz, pm, _pc in props
                if abs(pz - -672.0) <= 160
            )
            if 70 <= near[0] <= 230:
                print(f"pos=({x},{y}) d=({dx},{dy}) nearest={near[0]:.1f} {near[1]}")
