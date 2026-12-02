# -*- coding: utf-8 -*-
"""第三十一批候选落点：站台保洁 + 海岛营地炊事/座位。

只读 BSP，输出候选；不改任何文件。
筛选口径：贴地、旋转包围盒分层不落 SOLID、离最近道具 70~230、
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
        "anchor": (-3050, 500, -670),
        "camera": (-3300, 200, -610),
        "yaw": 61,
        "model": "models/props_unique/mopbucket01.mdl",
        "target": "m2_detail_mopbucket2",
        "model_yaw": 0,
        "range": 180,
        "floor_tol": 20,
        "min_new_dist": 100,
        "ideal_nearest": 130,
        "note": "行李堆与售货机之间的站台保洁落点",
    },
    {
        "map": "metro_c3",
        "anchor": (-2980, 300, -670),
        "camera": (-3100, 0, -610),
        "yaw": 90,
        "model": "models/props_interiors/trashcan01.mdl",
        "target": "m3_detail_trashcan2",
        "model_yaw": 0,
        "range": 180,
        "floor_tol": 20,
        "min_new_dist": 100,
        "ideal_nearest": 130,
        "note": "拖把桶旁的站台垃圾桶，补齐保洁角",
    },
    {
        "map": "island_c3",
        "anchor": (2050, 1470, 840),
        "camera": (2200, 1800, 950),
        "yaw": 245,
        "model": "models/props_interiors/bbq_grill.mdl",
        "target": "i3_detail_grill2",
        "model_yaw": 200,
        "range": 180,
        "floor_tol": 30,
        "min_new_dist": 100,
        "ideal_nearest": 140,
        "note": "野餐桌北侧补烧烤炉，给码头营地一个炊事角",
    },
    {
        "map": "island_c1",
        "anchor": (1260, 220, 700),
        "camera": (1450, 350, 800),
        "yaw": 230,
        "model": "models/props_urban/plastic_chair001.mdl",
        "target": "i1_detail_campchair2",
        "model_yaw": 0,
        "range": 180,
        "floor_tol": 30,
        "min_new_dist": 100,
        "ideal_nearest": 120,
        "note": "篝火另一侧补第二把白椅，和现有营地椅围成对坐",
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
    ap.add_argument("--out", default=str(ROOT / "reports" / "all_maps_detail_round31_candidates_20261123.json"))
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
                # 从锚点高度向上 900 找最高地面，允许站台/坡地高度差
                floor = find_floor(bsp, x, y, ref[2] + 900, ref[2] - 60)
                if floor is None or abs(floor[0] - ref[2]) > cfg.get("floor_tol", 160):
                    continue
                floor_z, mat = floor
                z_model = floor_z - hmin[2] + 0.5

                # 模型全高分四层检查，不只查脚底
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
