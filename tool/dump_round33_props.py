# -*- coding: utf-8 -*-
"""只读：列出第三十三批候选区域附近的已有道具，辅助避让和找参照物。"""
from __future__ import annotations

import math
from pathlib import Path
import sys

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
from plan_round7 import existing_props  # noqa: E402

MAPS = {
    "metro_c2": ROOT / "maps" / "campaign" / "metro_c2.bsp",
    "metro_c3": ROOT / "maps" / "campaign" / "metro_c3.bsp",
    "maze_alone": ROOT / "maps" / "maze_alone.bsp",
    "island_c3": ROOT / "maps" / "campaign" / "island_c3.bsp",
}
ANCHORS = {
    "metro_c2": [(-2600, 350, -670), (-1900, 250, -670), (-3100, 350, -670)],
    "metro_c3": [(-2400, 300, -670), (-3000, 350, -670), (-1900, 400, -670)],
    "maze_alone": [(1900, 2000, 0), (1500, 2100, 0), (2000, 2300, 0)],
    "island_c3": [(2000, 1600, 860), (2200, 1800, 860), (1800, 1900, 860)],
}

for map_name, anchors in ANCHORS.items():
    props = existing_props(MAPS[map_name])
    print(f"\n===== {map_name} =====")
    for ax, ay, az in anchors:
        print(f"-- anchor {ax} {ay} {az}")
        rows = []
        for px, py, pz, model, cls in props:
            dist = math.hypot(px - ax, py - ay)
            if dist <= 450 and abs(pz - az) <= 180:
                rows.append((dist, px, py, pz, model, cls))
        for row in sorted(rows)[:35]:
            print(f"{row[0]:7.1f} ({row[1]:7.0f} {row[2]:7.0f} {row[3]:8.1f}) {row[4]} {row[5]}")
