# -*- coding: utf-8 -*-
"""地铁 c2 备选点：视线 + 最近道具距离。"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from check_round5_points import find_floor_near  # noqa: E402
from plan_round5 import MAPS, MODEL_HALF, MODEL_HULL_MIN, existing_props, fov_ok, line_of_sight, solid_at  # noqa: E402
from srctools.bsp import BSP  # noqa: E402

bsp = BSP(MAPS["metro_c2"]["bsp"])
cam = MAPS["metro_c2"]["camera"]
yaw = MAPS["metro_c2"]["yaw"]
model = "models/props_junk/trashcluster01b.mdl"
ref_z = -659.77
props = existing_props(MAPS["metro_c2"]["bsp"])
for x, y in [(-2750, 500), (-2700, 300), (-2800, 300), (-2900, 300), (-2800, 200), (-2900, 200), (-2900, 150), (-3000, 250), (-2700, 150)]:
    floor = find_floor_near(bsp, x, y, ref_z)
    if floor is None:
        print(f"({x},{y}) NO_FLOOR")
        continue
    floor_z, mat = floor
    z = floor_z - MODEL_HULL_MIN[model] + 0.5
    hx, hy = MODEL_HALF[model]
    samples = [(x, y)] + [(x + sx * hx, y + sy * hy) for sx in (-1, 1) for sy in (-1, 1)]
    solid = [s for s in samples if solid_at(bsp, s[0], s[1], z + 30)]
    los = line_of_sight(bsp, cam, (x, y, z + 40))
    fov = fov_ok(cam, yaw, (x, y, z + 40))
    nearest = None
    for px, py, pz, pm in props:
        if abs(pz - floor_z) > 160:
            continue
        d = math.hypot(px - x, py - y)
        if nearest is None or d < nearest[0]:
            nearest = (d, pm)
    print(f"({x},{y}) z={z:.1f} solid={len(solid)} los={los} fov={fov} nearest={nearest[0]:.1f} {nearest[1]}")
