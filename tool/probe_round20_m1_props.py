# -*- coding: utf-8 -*-
"""只读：列出 metro_c1 上层候车平台附近的现有 prop 坐标，辅助避让。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from plan_round7 import ROOT, existing_props  # noqa: E402

bsp = ROOT / "maps" / "campaign" / "metro_c1.bsp"
for x, y, z, model, cls in sorted(existing_props(bsp), key=lambda p: (p[0], p[1])):
    if -1550 <= x <= -750 and -1450 <= y <= -750:
        print(f"({x:8.1f},{y:8.1f},{z:8.1f}) {cls:20s} {model}")
