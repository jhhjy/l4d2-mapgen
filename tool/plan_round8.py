# -*- coding: utf-8 -*-
"""第八批候选落点：街道家具、站台小垃圾、海岛火堆椅、农场手推车。

只读 BSP/VMF，输出 reports/all_maps_detail_round8_candidates_20261122.json。
筛选逻辑沿用第七批：贴地、四角不落 SOLID、离最近 prop 70~220、
机位视线/FOV、同图新件不重叠。迷宫已有 84 个 prop，本批跳过。
"""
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

TASKS = [
    {
        "map": "skyscraper_c1",
        "bsp": ROOT / "maps/campaign/skyscraper_c1.bsp",
        "anchor": (-2350, -1950, 596),
        "camera": (-2500, -2200, 700),
        "yaw": 35,
        "model": "models/props_street/newspaper_dispensers.mdl",
        "target": "c1_detail_newsrack",
        "range": 220,
    },
    {
        "map": "skyscraper_c2",
        "bsp": ROOT / "maps/campaign/skyscraper_c2.bsp",
        "anchor": (1800, 2400, 378),
        "camera": (1950, 2000, 420),
        "yaw": 110,
        "model": "models/props_street/mail_dropbox.mdl",
        "target": "c2_detail_mailbox",
        "range": 220,
    },
    {
        "map": "skyscraper_c3",
        "bsp": ROOT / "maps/campaign/skyscraper_c3.bsp",
        "anchor": (1500, 1900, 382),
        "camera": (2000, 1250, 540),
        "yaw": 123,
        "model": "models/props_urban/shopping_cart001.mdl",
        "target": "c3_detail_cart",
        "range": 240,
    },
    {
        "map": "metro_c1",
        "bsp": ROOT / "maps/campaign/metro_c1.bsp",
        "anchor": (-1150, -1350, -664),
        "camera": (-1050, -1250, -660),
        "yaw": 205,
        "model": "models/props_fairgrounds/garbage_pizza_box.mdl",
        "target": "m1_detail_pizzabox",
        "range": 200,
    },
    {
        "map": "metro_c2",
        "bsp": ROOT / "maps/campaign/metro_c2.bsp",
        "anchor": (-2500, 150, -670),
        "camera": (-2950, 450, -610),
        "yaw": 0,
        "model": "models/props/cs_militia/newspaperstack01.mdl",
        "target": "m2_detail_newspaper",
        "range": 220,
    },
    {
        "map": "metro_c3",
        "bsp": ROOT / "maps/campaign/metro_c3.bsp",
        "anchor": (-2750, 320, -664),
        "camera": (-3100, 330, -610),
        "yaw": 5,
        "model": "models/props_interiors/styrofoam_cups.mdl",
        "target": "m3_detail_cups",
        "range": 220,
    },
    {
        "map": "island_c1",
        "bsp": ROOT / "maps/campaign/island_c1.bsp",
        "anchor": (1700, 500, 687),
        "camera": (1500, 50, 800),
        "yaw": 37,
        "model": "models/props_fairgrounds/metal_cart.mdl",
        "target": "i1_detail_cart",
        "range": 240,
    },
    {
        "map": "island_c2",
        "bsp": ROOT / "maps/campaign/island_c2.bsp",
        "anchor": (-1600, -1850, 1213),
        "camera": (-1600, -1700, 1360),
        "yaw": 245,
        "model": "models/props_urban/plastic_chair001.mdl",
        "target": "i2_detail_chair",
        "range": 220,
    },
    {
        "map": "island_c3",
        "bsp": ROOT / "maps/campaign/island_c3.bsp",
        "anchor": (2000, 1600, 862),
        "camera": (2050, 1500, 1000),
        "yaw": 106,
        "model": "models/props_urban/plastic_chair001.mdl",
        "target": "i3_detail_chair",
        "range": 220,
    },
    {
        "map": "wheat_c1",
        "bsp": ROOT / "maps/campaign/wheat_c1.bsp",
        "anchor": (2600, 1400, 523),
        "camera": (2740, 1045, 540),
        "yaw": 100,
        "model": "models/props_fairgrounds/metal_cart.mdl",
        "target": "wheat_detail_cart",
        "range": 260,
    },
]


def bad_floor_material(mat: str) -> bool:
    """墙面顶/天花板不能当落地面；这些材质名是第七批踩过的坑。"""
    m = mat.lower()
    return (
        m.startswith("metal/")
        or "metalwall" in m
        or "metal_corrugated" in m
        or "ceiling" in m
    )


def main() -> int:
    """逐任务打射线找地面，并输出每图 top 8 候选。"""
    out = {}
    per_map_placed: dict[str, list[tuple[float, float, str]]] = {}
    for cfg in TASKS:
        key = f"{cfg['map']}:{cfg['target']}"
        bsp = BSP(cfg["bsp"])
        props = existing_props(cfg["bsp"])
        hmin, hmax = model_hull(cfg["model"])
        half_x = max(abs(hmin[0]), abs(hmax[0])) + 4
        half_y = max(abs(hmin[1]), abs(hmax[1])) + 4
        ref = cfg["anchor"]
        rng = cfg["range"]
        step = 20
        candidates = []
        placed = per_map_placed.setdefault(cfg["map"], [])
        for ix in range(-rng, rng + 1, step):
            for iy in range(-rng, rng + 1, step):
                x = ref[0] + ix
                y = ref[1] + iy
                floor = find_floor(bsp, x, y, ref[2] + 900, ref[2])
                if floor is None:
                    continue
                floor_z, mat = floor
                # 先命中墙顶/天花板时，从锚点稍下方重新打一次，避免把
                # 墙顶当成地面（第七批 m3 已踩过这个坑）。
                if bad_floor_material(mat):
                    floor = find_floor(bsp, x, y, ref[2] - 20, ref[2])
                    if floor is None:
                        continue
                    floor_z, mat = floor
                    if bad_floor_material(mat):
                        continue
                z_model = floor_z - hmin[2] + 0.5
                samples = [(x, y)]
                for sx in (-1, 1):
                    for sy in (-1, 1):
                        samples.append((x + sx * half_x, y + sy * half_y))
                if any(solid_at(bsp, sx, sy, z_model + 30) for sx, sy in samples):
                    continue
                # 同图新件之间至少留 70 单位，避免互相穿插。
                if any(math.hypot(x - px, y - py) < 70 for px, py, _t in placed):
                    continue
                nearest = None
                for px, py, pz, pm, _pc in props:
                    if abs(pz - floor_z) > 160:
                        continue
                    dist = math.hypot(px - x, py - y)
                    if nearest is None or dist < nearest[0]:
                        nearest = (dist, pm)
                if nearest and not (70 <= nearest[0] <= 220):
                    continue
                target = (x, y, z_model + 40)
                if not line_of_sight(bsp, cfg["camera"], target):
                    continue
                if not fov_ok(cfg["camera"], cfg["yaw"], target):
                    continue
                cam_dist = math.sqrt(
                    sum((target[i] - cfg["camera"][i]) ** 2 for i in range(3))
                )
                if not (120 <= cam_dist <= 1100):
                    continue
                candidates.append(
                    {
                        "x": round(x, 2),
                        "y": round(y, 2),
                        "floor_z": round(floor_z, 2),
                        "z": round(z_model, 2),
                        "floor_mat": mat,
                        "cam_dist": round(cam_dist, 1),
                        "nearest_dist": None if nearest is None else round(nearest[0], 1),
                        "nearest_model": None if nearest is None else nearest[1],
                        "half": [round(half_x, 1), round(half_y, 1)],
                        "score": round(
                            abs((nearest[0] if nearest else 120) - 100) * 2
                            + cam_dist * 0.08,
                            2,
                        ),
                    }
                )
        candidates.sort(key=lambda c: c["score"])
        if candidates:
            best = candidates[0]
            placed.append((best["x"], best["y"], cfg["target"]))
        out[key] = {
            "map": cfg["map"],
            "bsp": str(cfg["bsp"]),
            "target": cfg["target"],
            "model": cfg["model"],
            "camera": list(cfg["camera"]),
            "yaw": cfg["yaw"],
            "anchor": list(ref),
            "hull_min": list(hmin),
            "hull_max": list(hmax),
            "top": candidates[:8],
        }
        print(f"--- {key}: {len(candidates)} candidates")
        for c in candidates[:5]:
            print(
                f"  ({c['x']:.0f},{c['y']:.0f}) z={c['z']:.1f} "
                f"mat={c['floor_mat']} cam={c['cam_dist']:.0f} "
                f"nearest={c['nearest_dist']} {c['nearest_model']}"
            )

    plan_path = ROOT / "reports" / "all_maps_detail_round8_candidates_20261122.json"
    plan_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {plan_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
