# -*- coding: utf-8 -*-
"""第三十三批备选：island_c3 营地烧烤工具桶候选落点。

只读 BSP，输出候选；不改任何文件。
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from plan_round7 import (
    ROOT, BSP, existing_props, find_floor, fov_ok, line_of_sight, model_hull, solid_at,
)

TASKS = [{
    "map": "island_c3",
    "anchor": (2160, 1500, 860),
    "camera": (2300, 1500, 920),
    "yaw": 180,
    "model": "models/props_interiors/bucket_tools02.mdl",
    "target": "i3_detail_toolbucket",
    "model_yaw": 0,
    "range": 220,
    "floor_tol": 30,
    "min_new_dist": 100,
    "ideal_nearest": 130,
    "note": "营地烧烤炉南侧补一只工具桶，做烧烤/维修生活痕迹",
}]
BSP_PATHS = {"island_c3": ROOT / "maps" / "campaign" / "island_c3.bsp"}


def rotated_half(hmin, hmax, yaw: float):
    hx = max(abs(hmin[0]), abs(hmax[0]))
    hy = max(abs(hmin[1]), abs(hmax[1]))
    t = math.radians(yaw)
    c, s = abs(math.cos(t)), abs(math.sin(t))
    return hx * c + hy * s, hx * s + hy * c


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "reports" / "all_maps_detail_round33_i3_candidates_20261123.json"))
    args = ap.parse_args()
    out = {}
    for cfg in TASKS:
        bsp_path = BSP_PATHS[cfg["map"]]
        bsp = BSP(bsp_path)
        props = existing_props(bsp_path)
        hmin, hmax = model_hull(cfg["model"])
        half_x, half_y = rotated_half(hmin, hmax, cfg["model_yaw"])
        ref = cfg["anchor"]
        candidates = []
        for ix in range(-cfg["range"], cfg["range"] + 1, 10):
            for iy in range(-cfg["range"], cfg["range"] + 1, 10):
                x, y = ref[0] + ix, ref[1] + iy
                floor = find_floor(bsp, x, y, ref[2] + 900, ref[2] - 90)
                if floor is None or abs(floor[0] - ref[2]) > cfg["floor_tol"]:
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
                if not line_of_sight(bsp, cfg["camera"], target) or not fov_ok(cfg["camera"], cfg["yaw"], target):
                    continue
                cam_dist = math.dist(cfg["camera"], target)
                if not (120 <= cam_dist <= 900):
                    continue
                candidates.append({
                    "x": x, "y": y, "floor_z": round(floor_z, 2), "z": round(z_model, 3),
                    "floor_mat": mat, "cam_dist": round(cam_dist, 1),
                    "nearest_dist": round(nearest[0], 1) if nearest else None,
                    "nearest_model": nearest[1] if nearest else None,
                    "half_x": round(half_x, 1), "half_y": round(half_y, 1),
                })
        candidates.sort(key=lambda c: (abs((c["nearest_dist"] or 0) - cfg["ideal_nearest"]), c["cam_dist"]))
        out[f"{cfg['map']}:{cfg['target']}"] = {
            "map": cfg["map"], "anchor": list(ref), "camera": list(cfg["camera"]),
            "yaw": cfg["yaw"], "model": cfg["model"], "model_yaw": cfg["model_yaw"],
            "target": cfg["target"], "hull_min": list(hmin), "hull_max": list(hmax),
            "note": cfg["note"], "top": candidates[:16],
        }
        print(f"{cfg['map']:12s} {cfg['target']:24s} candidates={len(candidates)}")
        for c in candidates[:10]:
            print(f"  ({c['x']:.0f},{c['y']:.0f}) z={c['z']:.1f} cam={c['cam_dist']:.0f} nearest={c['nearest_dist']} {c['nearest_model']}")
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
