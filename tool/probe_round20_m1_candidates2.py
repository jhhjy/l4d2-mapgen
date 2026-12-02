# -*- coding: utf-8 -*-
"""只读：批量评估 metro_c1 候车扶手椅候选点，挑一个远离现有道具又可见的位置。"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from plan_round7 import ROOT, BSP, existing_props, find_floor, line_of_sight, model_hull, solid_at  # noqa: E402

MODEL = "models/props_interiors/chairlobby01.mdl"
CAM = (-1450, -1050, -610)
POINTS = [
    (-1300, -950),
    (-1320, -950),
    (-1350, -950),
    (-1280, -950),
    (-1250, -950),
    (-1250, -900),
    (-1200, -900),
    (-1250, -1000),
    (-1200, -1000),
    (-1450, -900),
]

bsp_path = ROOT / "maps" / "campaign" / "metro_c1.bsp"
bsp = BSP(bsp_path)
props = existing_props(bsp_path)
hmin, hmax = model_hull(MODEL)
hx = max(abs(hmin[0]), abs(hmax[0]))
hy = max(abs(hmin[1]), abs(hmax[1]))
for x, y in POINTS:
    floor = find_floor(bsp, x, y, 400, -672)
    if floor is None:
        print(f"({x},{y}) NO FLOOR")
        continue
    z = floor[0] - hmin[2] + 0.5
    near = min((math.hypot(px - x, py - y), pm) for px, py, pz, pm, _cls in props if abs(pz - floor[0]) <= 160)
    corners = all(
        not solid_at(bsp, x + sx * hx, y + sy * hy, z + 4) and not solid_at(bsp, x + sx * hx, y + sy * hy, z + 20)
        for sx in (-1, 0, 1)
        for sy in (-1, 0, 1)
        if not (sx == 0 and sy == 0)
    )
    los = line_of_sight(bsp, CAM, (x, y, z + 20))
    yaw = math.degrees(math.atan2(y - CAM[1], x - CAM[0]))
    dist = math.hypot(x - CAM[0], y - CAM[1])
    print(
        f"({x},{y}) floor={floor[0]} z={z:.3f} nearest={near[0]:.1f} {near[1]} "
        f"corners={corners} los={los} yaw={yaw:.1f} dist={dist:.1f}"
    )
