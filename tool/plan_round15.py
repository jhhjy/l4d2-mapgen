# -*- coding: utf-8 -*-
"""第十五批候选落点：海岛营地睡眠区 + 麦田拖拉机。

只读 BSP，输出候选；不改任何文件。
筛选：贴地、按真实 yaw 旋转后的包围盒查九点、离最近道具 70~230、
机位视线/FOV、机位距离 120~900。
"""
from __future__ import annotations

import json
import math
import argparse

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

TASKS = [
    {
        "map": "island_c1",
        "anchor": (1250, 60, 710),
        "camera": (1250, -180, 780),
        "yaw": 90,
        "model": "models/props_equipment/sleeping_bag1.mdl",
        "target": "i1_detail_sleeping_bag",
        "model_yaw": 50,
        "range": 160,
    },
    {
        "map": "island_c2",
        "anchor": (-1550, -2050, 1205),
        "camera": (-1550, -2320, 1280),
        "yaw": 90,
        "model": "models/props_equipment/sleeping_bag2.mdl",
        "target": "i2_detail_sleeping_bag",
        "model_yaw": 30,
        "range": 180,
    },
    {
        "map": "island_c3",
        "anchor": (2290, 1590, 850),
        "camera": (2470, 1750, 930),
        "yaw": 225,
        "model": "models/props_equipment/sleeping_bag2.mdl",
        "target": "i3_detail_sleeping_bag2",
        "model_yaw": 115,
        "range": 160,
    },
    {
        "map": "wheat_c1",
        "anchor": (1720, 2640, 519),
        "camera": (1720, 2280, 660),
        "yaw": 90,
        "model": "models/props_vehicles/tractor.mdl",
        "target": "wheat_detail_tractor",
        "model_yaw": 0,
        "range": 260,
    },
]

BSP_PATHS = {
    name: ROOT / "maps" / ("campaign" if name != "maze_alone" else "") / f"{name}.bsp"
    for name in {t["map"] for t in TASKS}
}


def rotated_half(hmin, hmax, yaw: float):
    """按真实 yaw 计算模型在平面上的半宽/半长，避免用保守正方形误杀拖拉机。"""
    hx = max(abs(hmin[0]), abs(hmax[0]))
    hy = max(abs(hmin[1]), abs(hmax[1]))
    t = math.radians(yaw)
    c, s = abs(math.cos(t)), abs(math.sin(t))
    return hx * c + hy * s, hx * s + hy * c


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--maps", nargs="*", default=None, help="只扫描这些图")
    args = ap.parse_args()
    out = {}
    for cfg in TASKS:
        if args.maps and cfg["map"] not in args.maps:
            continue
        bsp_path = BSP_PATHS[cfg["map"]]
        bsp = BSP(bsp_path)
        props = existing_props(bsp_path)
        hmin, hmax = model_hull(cfg["model"])
        half_x, half_y = rotated_half(hmin, hmax, cfg["model_yaw"])
        ref = cfg["anchor"]
        candidates = []
        for ix in range(-cfg["range"], cfg["range"] + 1, 10):
            for iy in range(-cfg["range"], cfg["range"] + 1, 10):
                x = ref[0] + ix
                y = ref[1] + iy
                floor = find_floor(bsp, x, y, ref[2] + 900, ref[2])
                if floor is None or abs(floor[0] - ref[2]) > 160:
                    continue
                floor_z, mat = floor
                z_model = floor_z - hmin[2] + 0.5
                blocked = False
                for sx in (-1, 0, 1):
                    for sy in (-1, 0, 1):
                        if sx == 0 and sy == 0:
                            continue
                        if (
                            solid_at(bsp, x + sx * half_x, y + sy * half_y, z_model + 4)
                            or solid_at(bsp, x + sx * half_x, y + sy * half_y, z_model + 20)
                        ):
                            blocked = True
                if blocked or solid_at(bsp, x, y, z_model + 4):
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
                target = (x, y, z_model + 20)
                if not line_of_sight(bsp, cfg["camera"], target):
                    continue
                if not fov_ok(cfg["camera"], cfg["yaw"], target):
                    continue
                cam_dist = math.sqrt(
                    (target[0] - cfg["camera"][0]) ** 2
                    + (target[1] - cfg["camera"][1]) ** 2
                    + (target[2] - cfg["camera"][2]) ** 2
                )
                if not (120 <= cam_dist <= 900):
                    continue
                candidates.append(
                    {
                        "x": x,
                        "y": y,
                        "floor_z": round(floor_z, 2),
                        "z": round(z_model, 3),
                        "floor_mat": mat,
                        "cam_dist": round(cam_dist, 1),
                        "nearest_dist": round(nearest[0], 1) if nearest else None,
                        "nearest_model": nearest[1] if nearest else None,
                        "half_x": round(half_x, 1),
                        "half_y": round(half_y, 1),
                    }
                )
        candidates.sort(key=lambda c: (abs((c["nearest_dist"] or 0) - 150), c["cam_dist"]))
        out[f"{cfg['map']}:{cfg['target']}"] = {
            "map": cfg["map"],
            "anchor": list(ref),
            "camera": list(cfg["camera"]),
            "yaw": cfg["yaw"],
            "model": cfg["model"],
            "model_yaw": cfg["model_yaw"],
            "target": cfg["target"],
            "range": cfg["range"],
            "hull_min": list(hmin),
            "hull_max": list(hmax),
            "top": candidates[:10],
        }
        print(f"{cfg['map']:15s} {cfg['target']:24s} candidates={len(candidates)}")
        for c in candidates[:6]:
            print(
                f"  ({c['x']:.0f},{c['y']:.0f}) z={c['z']:.1f} mat={c['floor_mat']} "
                f"cam={c['cam_dist']:.0f} nearest={c['nearest_dist']} {c['nearest_model']}"
            )
    out_path = ROOT / "reports" / "all_maps_detail_round15_candidates_20261123.json"
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
