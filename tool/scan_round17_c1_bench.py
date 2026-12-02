# -*- coding: utf-8 -*-
"""快速扫描：高楼 c1 广场长椅候选点，只读，不写 BSP。"""
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))
from plan_round7 import BSP, existing_props, find_floor, fov_ok, line_of_sight, model_hull, solid_at

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
bsp_path = ROOT / "maps" / "campaign" / "skyscraper_c1.bsp"
bsp = BSP(bsp_path)
props = existing_props(bsp_path)
model = "models/props_urban/bench002.mdl"
hmin, hmax = model_hull(model)
half_x, half_y = max(abs(hmin[0]), abs(hmax[0])), max(abs(hmin[1]), abs(hmax[1]))
cam = (-2500, -2200, 700)
yaw = 19
ref = (-2250, -2000, 596)
candidates = []

for ix in range(-300, 301, 10):
    for iy in range(-300, 301, 10):
        x, y = ref[0] + ix, ref[1] + iy
        floor = find_floor(bsp, x, y, ref[2] + 900, ref[2])
        if floor is None or abs(floor[0] - ref[2]) > 160:
            continue
        floor_z, mat = floor
        z = floor_z - hmin[2] + 0.5
        blocked = False
        for sx in (-1, 0, 1):
            for sy in (-1, 0, 1):
                if sx == 0 and sy == 0:
                    continue
                if solid_at(bsp, x + sx * half_x, y + sy * half_y, z + 4) or solid_at(bsp, x + sx * half_x, y + sy * half_y, z + 20):
                    blocked = True
        if blocked or solid_at(bsp, x, y, z + 4):
            continue
        nearest = None
        for px, py, pz, pm, _pc in props:
            if abs(pz - floor_z) > 160:
                continue
            dist = math.hypot(px - x, py - y)
            if nearest is None or dist < nearest[0]:
                nearest = (dist, pm)
        if nearest and not (70 <= nearest[0] <= 230):
            continue
        target = (x, y, z + 20)
        if not line_of_sight(bsp, cam, target) or not fov_ok(cam, yaw, target):
            continue
        cam_dist = math.sqrt((x - cam[0]) ** 2 + (y - cam[1]) ** 2 + (z + 20 - cam[2]) ** 2)
        if not (120 <= cam_dist <= 900):
            continue
        candidates.append((x, y, round(floor_z, 2), round(z, 3), round(cam_dist, 1), round(nearest[0], 1), nearest[1]))

candidates.sort(key=lambda c: (abs(c[5] - 150), c[4]))
print("candidates", len(candidates))
for c in candidates[:12]:
    print(c)
