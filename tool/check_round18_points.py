# -*- coding: utf-8 -*-
"""第十八批逐点复核：真实 yaw 旋转后的 AABB、z+4/z+20 九点、LOS/FOV、新件间距。"""
from __future__ import annotations

import argparse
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

PLAN = ROOT / "reports" / "all_maps_detail_plan_round18_20261123.json"
OUT = ROOT / "reports" / "all_maps_detail_round18_points_20261123.json"
CAM = {
    "metro_c2": (-3110, 510, -600, 324),
    "metro_c3": (-2700, 680, -650, 225),
    "maze_alone": (1552, 2250, 80, 37),
    "island_c2": (-2000, -2000, 1320, 243),
}


def rotated_extents(hmin, hmax, yaw: float):
    """按真实 yaw 旋转模型 8 个角，返回平面 AABB 偏移范围（含模型非对称包围盒）。"""
    t = math.radians(yaw)
    c, s = math.cos(t), math.sin(t)
    pts = []
    for x in (hmin[0], hmax[0]):
        for y in (hmin[1], hmax[1]):
            pts.append((x * c - y * s, x * s + y * c))
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), max(xs), min(ys), max(ys)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--maps", nargs="*", default=None, help="只复核这些图")
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    points = []
    for map_name, cfg in plan["maps"].items():
        if args.maps and map_name not in args.maps:
            continue
        bsp_path = Path(cfg["bsp"])
        bsp = BSP(bsp_path)
        props = existing_props(bsp_path)
        cam = CAM[map_name]
        map_points = []
        for item in cfg["add"]:
            model = item["model"]
            hmin, hmax = model_hull(model)
            min_x, max_x, min_y, max_y = rotated_extents(hmin, hmax, item["yaw"])
            half_x = max(abs(min_x), abs(max_x))
            half_y = max(abs(min_y), abs(max_y))
            floor = find_floor(bsp, item["x"], item["y"], item["z"] + 900, item["z"])
            if floor is None:
                raise RuntimeError(f"{item['target']} 找不到地面")
            floor_z, floor_mat = floor
            z = floor_z - hmin[2] + 0.5
            if abs(z - item["z"]) > 0.2:
                raise RuntimeError(f"{item['target']} plan z={item['z']} 应贴地 {z}")
            corners = True
            for cx in (min_x, max_x):
                for cy in (min_y, max_y):
                    if (
                        solid_at(bsp, item["x"] + cx, item["y"] + cy, z + 4)
                        or solid_at(bsp, item["x"] + cx, item["y"] + cy, z + 20)
                    ):
                        corners = False
            center = not solid_at(bsp, item["x"], item["y"], z + 4)
            near = None
            for px, py, pz, pm, _pc in props:
                if abs(pz - floor_z) > 160:
                    continue
                if pm == model and math.hypot(px - item["x"], py - item["y"]) < 2:
                    continue
                d = math.hypot(px - item["x"], py - item["y"])
                if near is None or d < near[0]:
                    near = (d, pm)
            new_dist = None
            for old in map_points:
                d = math.hypot(old["x"] - item["x"], old["y"] - item["y"])
                if new_dist is None or d < new_dist[0]:
                    new_dist = (d, old["target"])
            target = (item["x"], item["y"], z + 20)
            los = line_of_sight(bsp, cam[:3], target)
            fov = fov_ok(cam[:3], cam[3], target)
            cam_dist = math.sqrt(
                (item["x"] - cam[0]) ** 2 + (item["y"] - cam[1]) ** 2 + (z + 20 - cam[2]) ** 2
            )
            new_ok = new_dist is None or new_dist[0] >= 100
            ok = (
                corners
                and center
                and (70 <= near[0] <= 230)
                and los
                and fov
                and (120 <= cam_dist <= 900)
                and new_ok
            )
            row = {
                "map": map_name,
                "target": item["target"],
                "model": model,
                "x": item["x"],
                "y": item["y"],
                "z": round(z, 4),
                "yaw": item["yaw"],
                "floor_z": floor_z,
                "floor_mat": floor_mat,
                "half_x": round(half_x, 2),
                "half_y": round(half_y, 2),
                "corners": corners,
                "center": center,
                "los": los,
                "fov": fov,
                "cam_dist": round(cam_dist, 1),
                "nearest_dist": round(near[0], 1),
                "nearest_model": near[1],
                "new_dist": None if new_dist is None else round(new_dist[0], 1),
                "new_neighbor": None if new_dist is None else new_dist[1],
                "ok": ok,
            }
            map_points.append(row)
            points.append(row)
            print(
                f"{map_name:15s} {item['target']:26s} {'OK' if ok else 'NG'} floor={floor_z} "
                f"nearest={near[0]:.1f} new={row['new_dist']} corners={corners} los={los} fov={fov}"
            )
    out_path = Path(args.out)
    out_path.write_text(
        json.dumps({"points": points, "all_ok": all(p["ok"] for p in points)}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"[WRITE] {out_path} all_ok={all(p['ok'] for p in points)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
