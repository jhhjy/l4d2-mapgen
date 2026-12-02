# -*- coding: utf-8 -*-
"""m2 售货机微调：在原点附近搜索不贴墙的 yaw/位置组合。"""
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
z = -672.0 - hmin[2] + 0.5
ox, oy = -2970, 410


def half(yaw):
    hx = max(abs(hmin[0]), abs(hmax[0]))
    hy = max(abs(hmin[1]), abs(hmax[1]))
    t = math.radians(yaw)
    c, s = abs(math.cos(t)), abs(math.sin(t))
    return hx * c + hy * s, hx * s + hy * c


for yaw in (180, 200, 225, 250):
    hx, hy = half(yaw)
    for dx in range(-30, 31, 10):
        for dy in range(-40, 31, 10):
            x, y = ox + dx, oy + dy
            corners = all(
                not solid_at(bsp, x + sx * hx, y + sy * hy, z + 4)
                and not solid_at(bsp, x + sx * hx, y + sy * hy, z + 20)
                for sx in (-1, 0, 1) for sy in (-1, 0, 1) if not (sx == 0 and sy == 0)
            )
            center = not solid_at(bsp, x, y, z + 4)
            if not (corners and center):
                continue
            near = min(
                (math.hypot(px - x, py - y), pm)
                for px, py, pz, pm, _pc in props
                if abs(pz - -672.0) <= 160
            )
            if not (70 <= near[0] <= 230):
                continue
            print(f"yaw={yaw} pos=({x},{y}) d=({dx},{dy}) nearest={near[0]:.1f} {near[1]}")
