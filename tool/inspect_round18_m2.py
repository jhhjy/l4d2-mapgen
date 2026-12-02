# -*- coding: utf-8 -*-
"""诊断 m2 售货机周围可站位置与视线，避免相机隔墙。"""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from plan_round7 import BSP, line_of_sight, solid_at  # noqa: E402

bsp = BSP(Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\metro_c2.bsp"))
item = (-2970, 410, -650.5)  # 目标取模型中上部
# 在目标周围找空位；z 取 -600（脚位 -662 附近）
for dx in (-260, -200, -140, -100, -60, 60, 100, 140, 200, 260):
    for dy in (-260, -200, -140, -100, -60, 60, 100, 140, 200, 260):
        x, y = item[0] + dx, item[1] + dy
        if not solid_at(bsp, x, y, -600):
            d = math.hypot(x - item[0], y - item[1])
            if d < 330 and line_of_sight(bsp, (x, y, -600), item):
                print(f"free cam=({x},{y},-600) dist={d:.0f} yaw_to_item={math.degrees(math.atan2(item[1]-y,item[0]-x))%360:.0f}")
