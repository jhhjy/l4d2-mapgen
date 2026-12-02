# -*- coding: utf-8 -*-
"""只读：导出第三十四批候选地图的全部 prop 坐标，便于找空位。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
from plan_round7 import existing_props  # noqa: E402

MAPS = {
    "metro_c3": ROOT / "maps" / "campaign" / "metro_c3.bsp",
    "skyscraper_c1": ROOT / "maps" / "campaign" / "skyscraper_c1.bsp",
    "island_c1": ROOT / "maps" / "campaign" / "island_c1.bsp",
    "wheat_c1": ROOT / "maps" / "campaign" / "wheat_c1.bsp",
}

for map_name, path in MAPS.items():
    print(f"\n===== {map_name} =====")
    props = existing_props(path)
    for i, (x, y, z, model, cls) in enumerate(sorted(props, key=lambda p: (p[1], p[0]))):
        print(f"{i:3d} ({x:8.1f} {y:8.1f} {z:9.2f}) {model} {cls}")
