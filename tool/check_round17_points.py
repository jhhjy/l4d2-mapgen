# -*- coding: utf-8 -*-
"""第十七批逐点复核：真实 yaw 旋转后的 AABB、z+4/z+20 九点、LOS/FOV、新件间距。"""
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

PLAN = ROOT / "reports" / "all_maps_detail_plan_round17_20261123.json"
OUT = ROOT / "reports" / "all_maps_detail_round17_points_20261123.json"
CAM = {
    "skyscraper_c3": (1500, 2450, 480, 270),
    "skyscraper_c1": (-2500, -2200, 700, 19),
    "island_c1": (1250, -100, 750, 90),
    "wheat_c1": (1720, 2280, 660, 90),
}


def rotated_half(hmin, hmax, yaw: float):
    """按真实 yaw 计算模型平面半宽/半长。"""
    hx = max(abs(hmin[0]), abs(hmax[0]))
    hy = max(abs(hmin[1]), abs(hmax[1]))
    t = math.radians(yaw)
    c, s = abs(math.cos(t)), abs(math.sin(t))
    return hx * c + hy * s, hx * s + hy * c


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
            half_x, half_y = rotated_half(hmin, hmax, item["yaw"])
            floor = find_floor(bsp, item["x"], item["y"], item["z"] + 900, item["z"])
            if floor is None:
                raise RuntimeError(f"{item['target']} 找不到地面")
            floor_z, floor_mat = floor
            z = floor_z - hmin[2] + 0.5
            if abs(z - item["z"]) > 0.2:
                raise RuntimeError(f"{item['target']} plan z={item['z']} 应贴地 {z}")
            corners = True
            for sx in (-1, 0, 1):
                for sy in (-1, 0, 1):
                    if sx == 0 and sy == 0:
                        continue
                    if (
                        solid_at(bsp, item["x"] + sx * half_x, item["y"] + sy * half_y, z + 4)
                        or solid_at(bsp, item["x"] + sx * half_x, item["y"] + sy * half_y, z + 20)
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
