# -*- coding: utf-8 -*-
"""地铁 c2 备选点视线扫描。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from check_round5_points import find_floor_near  # noqa: E402
from plan_round5 import MAPS, MODEL_HALF, MODEL_HULL_MIN, fov_ok, line_of_sight, solid_at  # noqa: E402
from srctools.bsp import BSP  # noqa: E402

bsp = BSP(MAPS["metro_c2"]["bsp"])
cam = MAPS["metro_c2"]["camera"]
yaw = MAPS["metro_c2"]["yaw"]
model = "models/props_junk/trashcluster01b.mdl"
ref_z = -659.77
points = [
    (-2850, 400), (-2800, 450), (-2850, 500), (-2900, 450), (-2800, 500),
    (-2700, 450), (-2750, 500), (-2950, 400), (-2900, 350), (-2700, 300),
    (-2800, 300), (-2900, 300), (-3000, 350), (-2600, 300),
]
for x, y in points:
    floor = find_floor_near(bsp, x, y, ref_z)
    if floor is None:
        print(f"({x},{y}) NO_FLOOR")
        continue
    floor_z, mat = floor
    z_model = floor_z - MODEL_HULL_MIN[model] + 0.5
    hx, hy = MODEL_HALF[model]
    samples = [(x, y)] + [(x + sx * hx, y + sy * hy) for sx in (-1, 1) for sy in (-1, 1)]
    solid = [s for s in samples if solid_at(bsp, s[0], s[1], z_model + 30)]
    los = line_of_sight(bsp, cam, (x, y, z_model + 40))
    fov = fov_ok(cam, yaw, (x, y, z_model + 40))
    print(f"({x},{y}) floor={floor_z:.1f} z={z_model:.1f} mat={mat} solid={len(solid)} los={los} fov={fov}")
