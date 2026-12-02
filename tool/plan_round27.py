# -*- coding: utf-8 -*-
"""第二十七批候选落点：地铁站台行李车/售货机 + 高楼广场邮筒 + 迷宫保洁点。

只读 BSP，输出候选；不改任何文件。沿用上一批筛选口径：贴地、旋转包围盒
九点不落 SOLID、离最近道具 70~230、机位视线/FOV、机位距离 120~900。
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
        "map": "metro_c2",
        "anchor": (-2500, 450, -670),
        "camera": (-2720, 620, -610),
        "yaw": 334,
        "model": "models/props_interiors/hotel_cart.mdl",
        "target": "m2_detail_luggagecart",
        "model_yaw": 0,
        "range": 220,
        "floor_tol": 10,
        "min_new_dist": 100,
        "ideal_nearest": 150,
    },
    {
        "map": "metro_c3",
        "anchor": (-1980, 480, -670),
        "camera": (-2240, 650, -610),
        "yaw": 328,
        "model": "models/props_office/vending_machine01.mdl",
        "target": "m3_detail_vending",
        "model_yaw": 90,
        "range": 220,
        "floor_tol": 10,
        "min_new_dist": 100,
        "ideal_nearest": 150,
    },
    {
        "map": "skyscraper_c1",
        "anchor": (-1800, -2000, 596),
        "camera": (-1580, -2180, 660),
        "yaw": 141,
        "model": "models/props_street/mail_dropbox.mdl",
        "target": "c1_detail_mailbox",
        "model_yaw": 90,
        "range": 260,
        "floor_tol": 25,
        "min_new_dist": 100,
        "ideal_nearest": 145,
    },
    {
        "map": "maze_alone",
        "anchor": (1600, 2200, 2),
        "camera": (1420, 2350, 50),
        "yaw": 320,
        "model": "models/props_junk/dumpster_2.mdl",
        "target": "maze_detail_dumpster",
        "model_yaw": 0,
        "range": 220,
        "floor_tol": 20,
        "min_new_dist": 100,
        "ideal_nearest": 150,
    },
]

BSP_PATHS = {
    "skyscraper_c1": ROOT / "maps" / "campaign" / "skyscraper_c1.bsp",
    "metro_c2": ROOT / "maps" / "campaign" / "metro_c2.bsp",
    "metro_c3": ROOT / "maps" / "campaign" / "metro_c3.bsp",
    "maze_alone": ROOT / "maps" / "maze_alone.bsp",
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
    ap.add_argument("--out", default=str(ROOT / "reports" / "all_maps_detail_round27_candidates_20261123.json"))
    args = ap.parse_args()
    out = {}
    placed: dict[str, list[tuple[float, float, str]]] = {}

    for cfg in TASKS:
        if args.maps and cfg["map"] not in args.maps:
            continue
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
