# -*- coding: utf-8 -*-
"""第九批逐点复核：真实 yaw 旋转后的 AABB、z+4/z+20 四角、中心、LOS/FOV。"""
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

PLAN = ROOT / "reports" / "all_maps_detail_plan_round9b_20261122.json"
OUT = ROOT / "reports" / "all_maps_detail_round9b_points_20261122.json"
CAM = {
    "skyscraper_c1": (-2250, -2400, 700, 90),
    "skyscraper_c2": (1950, 2000, 420, 110),
    "skyscraper_c3": (1900, 1700, 500, 90),
    "island_c1": (1400, -20, 800, 40),
    "island_c2": (-1650, -1700, 1320, 225),
    "island_c3": (1950, 1550, 960, 120),
    "wheat_c1": (2740, 1045, 540, 100),
}


def rotated_half(hmin, hmax, yaw: float):
    """模型 AABB 绕 Z 轴转 yaw 后，在 X/Y 轴的半宽。"""
    hx = max(abs(hmin[0]), abs(hmax[0]))
    hy = max(abs(hmin[1]), abs(hmax[1]))
    t = math.radians(yaw)
    c, s = abs(math.cos(t)), abs(math.sin(t))
    return hx * c + hy * s, hx * s + hy * c


def main() -> int:
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    points = []
    for map_name, cfg in plan["maps"].items():
        bsp_path = Path(cfg["bsp"])
        bsp = BSP(bsp_path)
        props = existing_props(bsp_path)
        cam = CAM[map_name]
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
                d = math.hypot(px - item["x"], py - item["y"])
                if near is None or d < near[0]:
                    near = (d, pm)
            target = (item["x"], item["y"], z + 25)
            los = line_of_sight(bsp, cam[:3], target)
            fov = fov_ok(cam[:3], cam[3], target)
            cam_dist = math.sqrt(
                (item["x"] - cam[0]) ** 2 + (item["y"] - cam[1]) ** 2 + (z + 25 - cam[2]) ** 2
            )
            ok = corners and center and (70 <= near[0] <= 230) and los and fov and (120 <= cam_dist <= 700)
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
                "ok": ok,
            }
            points.append(row)
            print(f"{map_name:15s} {item['target']:24s} {'OK' if ok else 'NG'} floor={floor_z} mat={floor_mat} "
                  f"nearest={near[0]:.1f} {near[1]}")
    OUT.write_text(json.dumps({"points": points, "all_ok": all(p["ok"] for p in points)}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {OUT} all_ok={all(p['ok'] for p in points)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

