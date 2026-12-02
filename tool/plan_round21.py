# -*- coding: utf-8 -*-
"""第二十一批候选落点：高楼广场撤离残迹 + 迷宫轮椅。

只读 BSP，输出候选；不改任何文件。
沿用第二十批筛选口径：贴地、旋转包围盒九点不落 SOLID、离最近道具 70~230、
机位视线/FOV、机位距离 120~900、同图新件之间至少 100。
"""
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

TASKS = [
    {
        "map": "skyscraper_c1",
        "anchor": (-2250, -2050, 597),
        "camera": (-2500, -2200, 700),
        "yaw": 19,
        "model": "models/props_fairgrounds/foodcart.mdl",
        "target": "c1_detail_foodcart",
        "model_yaw": 212,
        "range": 260,
        "floor_tol": 10,
        "min_new_dist": 100,
        "ideal_nearest": 210,
    },
    {
        "map": "skyscraper_c2",
        "anchor": (1850, 2150, 378),
        "camera": (2100, 1900, 540),
        "yaw": 145,
        "model": "models/props_unique/atm01.mdl",
        "target": "c2_detail_atm",
        "model_yaw": 301,
        "range": 240,
        "floor_tol": 30,
        "min_new_dist": 100,
        "ideal_nearest": 155,
    },
    {
        "map": "skyscraper_c3",
        "anchor": (1450, 2200, 381),
        "camera": (1500, 2450, 480),
        "yaw": 270,
        "model": "models/props_street/stopsign01.mdl",
        "target": "c3_detail_stopsign",
        "model_yaw": 63,
        "range": 240,
        "floor_tol": 25,
        "min_new_dist": 100,
        "ideal_nearest": 150,
    },
    {
        "map": "maze_alone",
        "anchor": (2100, 2350, 0),
        "camera": (1552, 2250, 80),
        "yaw": 21,
        "model": "models/props_unique/wheelchair01.mdl",
        "target": "maze_detail_wheelchair",
        "model_yaw": 195,
        "range": 300,
        "floor_tol": 30,
        "min_new_dist": 100,
        "ideal_nearest": 150,
    },
]

BSP_PATHS = {
    name: ROOT / "maps" / ("campaign" if name != "maze_alone" else "") / f"{name}.bsp"
    for name in {t["map"] for t in TASKS}
}


def rotated_half(hmin, hmax, yaw: float):
    """按真实 yaw 计算模型平面半宽/半长（保守对称估算）。"""
    hx = max(abs(hmin[0]), abs(hmax[0]))
    hy = max(abs(hmin[1]), abs(hmax[1]))
    t = math.radians(yaw)
    c, s = abs(math.cos(t)), abs(math.sin(t))
    return hx * c + hy * s, hx * s + hy * c


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--maps", nargs="*", default=None, help="只扫描这些图")
    ap.add_argument("--bsp-dir", default=None, help="从指定备份目录读取 pre-round21 BSP，避免新实体污染候选表")
    ap.add_argument("--out", default=str(ROOT / "reports" / "all_maps_detail_round21_candidates_20261123.json"))
    args = ap.parse_args()
    out = {}
    placed: dict[str, list[tuple[float, float, str]]] = {}
    backup_dir = Path(args.bsp_dir) if args.bsp_dir else None

    for cfg in TASKS:
        if args.maps and cfg["map"] not in args.maps:
            continue
        if backup_dir:
            bsp_path = backup_dir / f"{cfg['map']}.bsp.before-round21.bsp"
        else:
            bsp_path = BSP_PATHS[cfg["map"]]
        bsp = BSP(bsp_path)
        props = existing_props(bsp_path)
        hmin, hmax = model_hull(cfg["model"])
        half_x, half_y = rotated_half(hmin, hmax, cfg["model_yaw"])
        ref = cfg["anchor"]
        already = placed.setdefault(cfg["map"], [])
        candidates = []

        for ix in range(-cfg["range"], cfg["range"] + 1, 10):
            for iy in range(-cfg["range"], cfg["range"] + 1, 10):
                x = ref[0] + ix
                y = ref[1] + iy
                floor = find_floor(bsp, x, y, ref[2] + 900, ref[2])
                if floor is None or abs(floor[0] - ref[2]) > cfg.get("floor_tol", 160):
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
                if any(math.hypot(x - px, y - py) < cfg["min_new_dist"] for px, py, _t in already):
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

        candidates.sort(key=lambda c: (abs((c["nearest_dist"] or 0) - cfg.get("ideal_nearest", 150)), c["cam_dist"]))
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
            "top": candidates[:12],
        }
        print(f"{cfg['map']:15s} {cfg['target']:26s} candidates={len(candidates)}")
        for c in candidates[:8]:
            print(
                f"  ({c['x']:.0f},{c['y']:.0f}) z={c['z']:.1f} mat={c['floor_mat']} "
                f"cam={c['cam_dist']:.0f} nearest={c['nearest_dist']} {c['nearest_model']}"
            )
        if candidates:
            top = candidates[0]
            already.append((top["x"], top["y"], cfg["target"]))

    out_path = Path(args.out)
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
