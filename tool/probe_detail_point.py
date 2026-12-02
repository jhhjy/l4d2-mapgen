# -*- coding: utf-8 -*-
"""单点落探针：检查贴地、包围盒、最近道具、机位 LOS/FOV。

用法示例：
  python tool/probe_detail_point.py metro_c2 -2820 120 -670.5 0 \
      models/props_interiors/hotel_cart.mdl -3000 60 -610 18
坐标均为脚位；机位同样给脚位，眼位由游戏内自动抬高。
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path

from plan_round7 import ROOT, BSP, existing_props, find_floor, fov_ok, line_of_sight, model_hull, solid_at

BSP_PATHS = {
    "skyscraper_c1": ROOT / "maps" / "campaign" / "skyscraper_c1.bsp",
    "skyscraper_c2": ROOT / "maps" / "campaign" / "skyscraper_c2.bsp",
    "skyscraper_c3": ROOT / "maps" / "campaign" / "skyscraper_c3.bsp",
    "metro_c1": ROOT / "maps" / "campaign" / "metro_c1.bsp",
    "metro_c2": ROOT / "maps" / "campaign" / "metro_c2.bsp",
    "metro_c3": ROOT / "maps" / "campaign" / "metro_c3.bsp",
    "maze_alone": ROOT / "maps" / "maze_alone.bsp",
    "island_c1": ROOT / "maps" / "campaign" / "island_c1.bsp",
    "island_c2": ROOT / "maps" / "campaign" / "island_c2.bsp",
    "island_c3": ROOT / "maps" / "campaign" / "island_c3.bsp",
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
    ap.add_argument("map")
    ap.add_argument("x", type=float)
    ap.add_argument("y", type=float)
    ap.add_argument("z", type=float)
    ap.add_argument("yaw", type=float)
    ap.add_argument("model")
    ap.add_argument("cam_x", type=float)
    ap.add_argument("cam_y", type=float)
    ap.add_argument("cam_z", type=float)
    ap.add_argument("cam_yaw", type=float)
    args = ap.parse_args()

    bsp_path = BSP_PATHS[args.map]
    bsp = BSP(bsp_path)
    props = existing_props(bsp_path)
    hmin, hmax = model_hull(args.model)
    half_x, half_y = rotated_half(hmin, hmax, args.yaw)
    expected_floor = args.z + hmin[2] - 0.5
    # 从实体上方 90 单位向下探测，避开玻璃雨棚等头顶构件
    floor = find_floor(bsp, args.x, args.y, args.z + 90, expected_floor)

    # 包围盒按四分之一高度分层取点，检查是否嵌进实体墙
    top_height = hmax[2] - hmin[2]
    sample_heights = sorted({
        4.0,
        round(top_height * 0.25, 2),
        round(top_height * 0.5, 2),
        round(top_height * 0.75, 2),
        round(top_height - 4.0, 2),
    })
    bad = []
    for sx in (-1, 0, 1):
        for sy in (-1, 0, 1):
            for dz in sample_heights:
                if solid_at(bsp, args.x + sx * half_x, args.y + sy * half_y, args.z + dz):
                    bad.append([sx, sy, round(args.z + dz, 2)])

    nearest = None
    if floor:
        for px, py, pz, pm, pc in props:
            if abs(pz - floor[0]) > 160:
                continue
            if math.hypot(px - args.x, py - args.y) < 1.5 and pm == args.model:
                continue
            dist = math.hypot(px - args.x, py - args.y)
            if nearest is None or dist < nearest[0]:
                nearest = (dist, pm, pz)

    camera = (args.cam_x, args.cam_y, args.cam_z)
    target_point = (args.x, args.y, args.z + 20)
    los = line_of_sight(bsp, camera, target_point)
    fov = fov_ok(camera, args.cam_yaw, target_point)
    cam_dist = math.dist(camera, target_point)

    print(f"floor={floor} expected={expected_floor:.2f}")
    print(f"solid_bad={len(bad)} {bad[:6]}")
    print(f"nearest={nearest} dist={nearest[0]:.1f}" if nearest else "nearest=None")
    print(f"los={los} fov={fov} cam_dist={cam_dist:.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
