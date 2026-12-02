# -*- coding: utf-8 -*-
"""诊断 m3 报刊箱周围可站位置与视线。"""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from plan_round7 import BSP, line_of_sight, solid_at  # noqa: E402

bsp = BSP(Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\metro_c3.bsp"))
item = (-2820, 560, -650.0)
for dx in (-300, -240, -180, -120, 120, 180, 240, 300):
    for dy in (-300, -240, -180, -120, 120, 180, 240, 300):
        x, y = item[0] + dx, item[1] + dy
        if not solid_at(bsp, x, y, -600):
            d = math.hypot(x - item[0], y - item[1])
            if d < 360 and line_of_sight(bsp, (x, y, -600), item):
                print(f"free cam=({x},{y},-600) dist={d:.0f} yaw_to_item={math.degrees(math.atan2(item[1]-y,item[0]-x))%360:.0f}")
