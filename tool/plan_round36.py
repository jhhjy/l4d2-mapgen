# -*- coding: utf-8 -*-
"""第三十六批候选落点：候车沙发茶几、站台蓝色邮筒、街角报刊箱、营地补给木箱。

只读 BSP，输出候选；不改任何文件。
筛选口径沿用第三十三/三十四批：贴地、旋转包围盒分层不落 SOLID、离最近道具 70~230、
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
        "map": "metro_c2",
        "anchor": (-2100, 350, -672),
        "camera": (-2100, 520, -610),
        "yaw": 270,
        "model": "models/props_interiors/coffee_table_rectangular.mdl",
        "target": "m2_detail_coffeetable",
        "model_yaw": 90,
        "range": 100,
        "floor_tol": 25,
        "min_new_dist": 100,
        "ideal_nearest": 100,
        "note": "候车沙发西端补一张长方形矮茶几，沙发、商业亭和长椅组成完整候车角",
    },
    {
        "map": "metro_c3",
        "anchor": (-2880, 300, -666),
        "camera": (-2880, 450, -630),
        "yaw": 270,
        "model": "models/props_street/mail_dropbox.mdl",
        "target": "m3_detail_mailbox",
        "model_yaw": 270,
        "range": 100,
        "floor_tol": 25,
        "min_new_dist": 100,
        "ideal_nearest": 90,
        "note": "站台长椅北侧补一只蓝色邮筒，做站台出口旁的投信点",
    },
    {
        "map": "maze_alone",
        "anchor": (1900, 700, 0),
        "camera": (1900, 1000, 60),
        "yaw": 270,
        "model": "models/props_street/newspaper_dispensers.mdl",
        "target": "maze_detail_newspaper",
        "model_yaw": 270,
        "range": 120,
        "floor_tol": 20,
        "min_new_dist": 100,
        "ideal_nearest": 110,
        "note": "街角消防栓旁补一组四联报刊箱，给废弃街区加一处街边售报点",
    },
    {
        "map": "island_c3",
        "anchor": (1900, 1580, 843),
        "camera": (1900, 1350, 900),
        "yaw": 90,
        "model": "models/props_junk/wood_crate002a.mdl",
        "target": "i3_detail_supplycrate",
        "model_yaw": 15,
        "range": 100,
        "floor_tol": 30,
        "min_new_dist": 100,
        "ideal_nearest": 90,
        "note": "营地野餐桌与白椅之间补一只木补给箱，和烧烤炉、冰桶、睡袋形成完整营地",
    },
]

BSP_PATHS = {
    name: ROOT / "maps" / "campaign" / f"{name}.bsp"
    for name in {t["map"] for t in TASKS}
}
BSP_PATHS["maze_alone"] = ROOT / "maps" / "maze_alone.bsp"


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
    ap.add_argument("--out", default=str(ROOT / "reports" / "all_maps_detail_round36_candidates_20261123.json"))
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
                floor = find_floor(bsp, x, y, ref[2] + 900, ref[2] - 90)
                if floor is None or abs(floor[0] - ref[2]) > cfg.get("floor_tol", 160):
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
                if any(math.hypot(x - px, y - py) < cfg["min_new_dist"] for px, py, _t in already):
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
                if not line_of_sight(bsp, cfg["camera"], target):
                    continue
                if not fov_ok(cfg["camera"], cfg["yaw"], target):
                    continue
                cam_dist = math.dist(cfg["camera"], target)
                if not (120 <= cam_dist <= 900):
                    continue

                candidates.append({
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
                })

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
            "note": cfg["note"],
            "top": candidates[:16],
        }
        print(f"{cfg['map']:15s} {cfg['target']:26s} candidates={len(candidates)}")
        for c in candidates[:10]:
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
