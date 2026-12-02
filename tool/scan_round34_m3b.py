# -*- coding: utf-8 -*-
"""第三十四批 m3 备选：保洁角旁再扫行李箱落点；只读 BSP。"""
from __future__ import annotations

import json
import math
from pathlib import Path

from plan_round7 import (
    ROOT,
    BSP,
    existing_props,
    find_floor,
    fov_ok,
    line_of_sight,
    model_hull,
    solid_at,
)
from plan_round34 import rotated_half

MAP = "metro_c3"
ANCHOR = (-3000, 380, -670)
CAMERA = (-3000, 220, -610)
YAW = 100
MODEL = "models/props_unique/airport/luggage1.mdl"
TARGET = "m3_detail_suitcase"
MODEL_YAW = 30
OUT = ROOT / "reports" / "all_maps_detail_round34_m3b_candidates_20261123.json"

candidates = []
bsp_path = ROOT / "maps" / "campaign" / f"{MAP}.bsp"
bsp = BSP(bsp_path)
props = existing_props(bsp_path)
hmin, hmax = model_hull(MODEL)
half_x, half_y = rotated_half(hmin, hmax, MODEL_YAW)
for ix in range(-130, 131, 10):
    for iy in range(-130, 131, 10):
        x = ANCHOR[0] + ix
        y = ANCHOR[1] + iy
        floor = find_floor(bsp, x, y, ANCHOR[2] + 900, ANCHOR[2] - 90)
        if floor is None or abs(floor[0] - ANCHOR[2]) > 25:
            continue
        floor_z, mat = floor
        z_model = floor_z - hmin[2] + 0.5
        top_h = hmax[2] - hmin[2]
        heights = sorted({4.0, round(top_h * 0.25, 2), round(top_h * 0.5, 2), round(top_h * 0.75, 2), round(top_h - 4.0, 2)})
        blocked = False
        for sx in (-1, 0, 1):
            for sy in (-1, 0, 1):
                for dz in heights:
                    if solid_at(bsp, x + sx * half_x, y + sy * half_y, z_model + max(0.0, dz)):
                        blocked = True
                        break
                if blocked:
                    break
            if blocked:
                break
        if blocked:
            continue
        nearest = None
        for px, py, pz, pm, _pc in props:
            if abs(pz - floor_z) > 180:
                continue
            dist = math.hypot(px - x, py - y)
            if nearest is None or dist < nearest[0]:
                nearest = (dist, pm)
        if nearest and not (70 <= nearest[0] <= 230):
            continue
        target = (x, y, z_model + 20)
        if not line_of_sight(bsp, CAMERA, target):
            continue
        if not fov_ok(CAMERA, YAW, target):
            continue
        cam_dist = math.dist(CAMERA, target)
        if not (120 <= cam_dist <= 900):
            continue
        candidates.append({
            "x": x, "y": y, "floor_z": round(floor_z, 2), "z": round(z_model, 3),
            "floor_mat": mat, "cam_dist": round(cam_dist, 1),
            "nearest_dist": round(nearest[0], 1) if nearest else None,
            "nearest_model": nearest[1] if nearest else None,
            "half_x": round(half_x, 1), "half_y": round(half_y, 1),
        })

candidates.sort(key=lambda c: (abs((c["nearest_dist"] or 0) - 120), c["cam_dist"]))
print(f"candidates={len(candidates)}")
for c in candidates[:14]:
    print(f"  ({c['x']:.0f},{c['y']:.0f}) z={c['z']:.1f} cam={c['cam_dist']:.0f} nearest={c['nearest_dist']} {c['nearest_model']}")
OUT.write_text(json.dumps({
    "map": MAP, "anchor": list(ANCHOR), "camera": list(CAMERA), "yaw": YAW,
    "model": MODEL, "model_yaw": MODEL_YAW, "target": TARGET,
    "hull_min": list(hmin), "hull_max": list(hmax), "top": candidates[:16],
}, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"[WRITE] {OUT}")
