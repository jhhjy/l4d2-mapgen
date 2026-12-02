# -*- coding: utf-8 -*-
"""第十六批候选落点：麦田草垛/油泵 + 城市广场电话亭/报刊箱。

只读 BSP，输出候选；不改任何文件。
筛选：贴地、旋转包围盒九点不落 SOLID、离最近道具 70~230、机位视线/FOV、
机位距离 120~900、新件之间至少 100。
"""
from __future__ import annotations

import argparse
import json
import math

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
        "anchor": (-2250, -1980, 596),
        "camera": (-2500, -2200, 700),
        "yaw": 19,
        "model": "models/props_equipment/phone_booth.mdl",
        "target": "c1_detail_phone_booth",
        "model_yaw": 0,
        "range": 260,
        "min_new_dist": 100,
    },
    {
        "map": "skyscraper_c2",
        "anchor": (1780, 2320, 360),
        "camera": (1900, 2550, 470),
        "yaw": 225,
        "model": "models/props_street/newspaper_dispensers.mdl",
        "target": "c2_detail_newspaper2",
        "model_yaw": 90,
        "range": 240,
        "min_new_dist": 100,
    },
    {
        "map": "wheat_c1",
        "anchor": (1800, 2550, 521),
        "camera": (1720, 2280, 660),
        "yaw": 90,
        "model": "models/props/de_inferno/hay_bail_stack.mdl",
        "target": "wheat_detail_haystack",
        "model_yaw": 0,
        "range": 300,
        "min_new_dist": 100,
    },
    {
        "map": "wheat_c1",
        "anchor": (1600, 2520, 521),
        "camera": (1720, 2280, 660),
        "yaw": 90,
        "model": "models/props_equipment/gas_pump.mdl",
        "target": "wheat_detail_gas_pump",
        "model_yaw": 180,
        "range": 240,
        "min_new_dist": 100,
    },
]

BSP_PATHS = {
    name: ROOT / "maps" / ("campaign" if name != "maze_alone" else "") / f"{name}.bsp"
    for name in {t["map"] for t in TASKS}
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
    ap.add_argument("--maps", nargs="*", default=None, help="只扫描这些图")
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
        print(f"{cfg['map']:15s} {cfg['target']:26s} candidates={len(candidates)}")
        for c in candidates[:6]:
            print(
                f"  ({c['x']:.0f},{c['y']:.0f}) z={c['z']:.1f} mat={c['floor_mat']} "
                f"cam={c['cam_dist']:.0f} nearest={c['nearest_dist']} {c['nearest_model']}"
            )
        if candidates:
            # 先用排序第一的候选占位，后续同图任务据此避让
            top = candidates[0]
            already.append((top["x"], top["y"], cfg["target"]))

    out_path = ROOT / "reports" / "all_maps_detail_round16_candidates_20261123.json"
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
