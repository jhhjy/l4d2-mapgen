# -*- coding: utf-8 -*-
"""只读：按地图导出全部 detail/道具坐标，便于找码头、广场与站台空位。"""
from __future__ import annotations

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

for map_name, path in MAPS.items():
    print(f"\n===== {map_name} =====")
    props = existing_props(path)
    for i, (x, y, z, model, cls) in enumerate(sorted(props, key=lambda p: (p[1], p[0]))):
        print(f"{i:3d} ({x:8.1f} {y:8.1f} {z:9.2f}) {model} {cls}")
