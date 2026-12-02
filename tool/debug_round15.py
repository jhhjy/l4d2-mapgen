# -*- coding: utf-8 -*-
"""只读诊断：统计麦田拖拉机候选被哪一步过滤掉。"""
from __future__ import annotations

import math

from plan_round7 import ROOT, BSP, existing_props, find_floor, fov_ok, line_of_sight, model_hull, solid_at
from plan_round15 import rotated_half

CASE = {
    "map": "wheat_c1",
    "ref": (1720, 2640, 519),
    "cam": (1720, 2280, 660),
    "yaw": 270,
    "model": "models/props_vehicles/tractor.mdl",
    "model_yaw": 90,
    "range": 260,
}

bsp_path = ROOT / "maps" / "campaign" / f"{CASE['map']}.bsp"
bsp = BSP(bsp_path)
props = existing_props(bsp_path)
hmin, hmax = model_hull(CASE["model"])
half_x, half_y = rotated_half(hmin, hmax, CASE["model_yaw"])
counts = {}
examples = []


def bump(reason):
    counts[reason] = counts.get(reason, 0) + 1


for ix in range(-CASE["range"], CASE["range"] + 1, 10):
    for iy in range(-CASE["range"], CASE["range"] + 1, 10):
        x, y = CASE["ref"][0] + ix, CASE["ref"][1] + iy
        floor = find_floor(bsp, x, y, CASE["ref"][2] + 900, CASE["ref"][2])
        if floor is None or abs(floor[0] - CASE["ref"][2]) > 160:
            bump("floor")
            continue
        floor_z, mat = floor
        z_model = floor_z - hmin[2] + 0.5
        bad = False
        for sx in (-1, 0, 1):
            for sy in (-1, 0, 1):
                if sx == 0 and sy == 0:
                    continue
                if solid_at(bsp, x + sx * half_x, y + sy * half_y, z_model + 4) or solid_at(
                    bsp, x + sx * half_x, y + sy * half_y, z_model + 20
                ):
                    bad = True
        if bad:
            bump("corners")
            continue
        nearest = None
        for px, py, pz, pm, _pc in props:
            if abs(pz - floor_z) > 160:
                continue
            dist = math.hypot(px - x, py - y)
            if nearest is None or dist < nearest[0]:
                nearest = (dist, pm)
        if nearest and not (70 <= nearest[0] <= 230):
            bump("nearest")
            if len(examples) < 8:
                examples.append((x, y, floor_z, mat, nearest, "nearest"))
            continue
        target = (x, y, z_model + 20)
        if not line_of_sight(bsp, CASE["cam"], target):
            bump("los")
            if len(examples) < 8:
                examples.append((x, y, floor_z, mat, nearest, "los"))
            continue
        if not fov_ok(CASE["cam"], CASE["yaw"], target):
            bump("fov")
            continue
        cam_dist = math.sqrt(sum((target[i] - CASE["cam"][i]) ** 2 for i in range(3)))
        if not (120 <= cam_dist <= 900):
            bump("camdist")
            continue
        bump("ok")

print(f"half_x={half_x:.1f} half_y={half_y:.1f}")
print(counts)
for e in examples:
    print("  ", e)
