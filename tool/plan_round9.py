# -*- coding: utf-8 -*-
"""第九批候选落点：城市户外桌/破损路牌、海岛营地桌与冰桶、农场午餐桌。

只读 BSP，输出候选；不改任何文件。
筛选：贴地、四角在 z+4 与 z+20 都不 SOLID、离最近道具 70~230、
机位视线/FOV。用保守包围盒，避免旋转后长边漏检。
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
        "anchor": (-2460, -2120, 595),
        "camera": (-2250, -2400, 700),
        "yaw": 90,
        "model": "models/props_urban/round_table_umbrella001.mdl",
        "target": "c1_detail_cafe_table",
        "range": 120,
    },
    {
        "map": "skyscraper_c2",
        "anchor": (1900, 2300, 356),
        "camera": (1950, 2000, 420),
        "yaw": 110,
        "model": "models/props_street/sign_broken2_frame.mdl",
        "target": "c2_detail_broken_sign",
        "range": 100,
    },
    {
        "map": "skyscraper_c3",
        "anchor": (1760, 2000, 380),
        "camera": (1900, 1700, 500),
        "yaw": 90,
        "model": "models/props_urban/round_table_umbrella002.mdl",
        "target": "c3_detail_market_table",
        "range": 120,
    },
    {
        "map": "island_c1",
        "anchor": (1620, 130, 705),
        "camera": (1400, -20, 800),
        "yaw": 40,
        "model": "models/props_interiors/table_picnic.mdl",
        "target": "i1_detail_picnic",
        "range": 100,
    },
    {
        "map": "island_c2",
        "anchor": (-1760, -1810, 1211),
        "camera": (-1650, -1700, 1320),
        "yaw": 225,
        "model": "models/props_urban/plastic_icechest001.mdl",
        "target": "i2_detail_icechest",
        "range": 100,
    },
    {
        "map": "island_c3",
        "anchor": (1860, 1660, 843),
        "camera": (1950, 1550, 960),
        "yaw": 120,
        "model": "models/props_urban/plastic_icechest001.mdl",
        "target": "i3_detail_icechest",
        "range": 100,
    },
    {
        "map": "wheat_c1",
        "anchor": (2590, 1260, 519),
        "camera": (2740, 1045, 540),
        "yaw": 100,
        "model": "models/props_interiors/table_picnic.mdl",
        "target": "wheat_detail_picnic",
        "range": 100,
    },
]

BSP_PATHS = {
    name: ROOT / "maps" / ("campaign" if name != "maze_alone" else "") / f"{name}.bsp"
    for name in {t["map"] for t in TASKS}
}


def main() -> int:
    out = {}
    for cfg in TASKS:
        bsp_path = BSP_PATHS[cfg["map"]]
        bsp = BSP(bsp_path)
        props = existing_props(bsp_path)
        hmin, hmax = model_hull(cfg["model"])
        # 保守包围盒：无论 yaw 怎么转，都不会超出这个方形半径。
        half = max(abs(v) for v in (*hmin, *hmax)) + 4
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
                for sx in (-1, 1):
                    for sy in (-1, 1):
                        if (
                            solid_at(bsp, x + sx * half, y + sy * half, z_model + 4)
                            or solid_at(bsp, x + sx * half, y + sy * half, z_model + 20)
                        ):
                            break
                    else:
                        continue
                    break
                else:
                    if solid_at(bsp, x, y, z_model + 4):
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
                    target = (x, y, z_model + 25)
                    if not line_of_sight(bsp, cfg["camera"], target):
                        continue
                    if not fov_ok(cfg["camera"], cfg["yaw"], target):
                        continue
                    cam_dist = math.sqrt(
                        (target[0] - cfg["camera"][0]) ** 2
                        + (target[1] - cfg["camera"][1]) ** 2
                        + (target[2] - cfg["camera"][2]) ** 2
                    )
                    if not (120 <= cam_dist <= 700):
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
                            "half": round(half, 1),
                            "score": round(
                                abs((nearest[0] if nearest else 120) - 120) * 2 + cam_dist * 0.08,
                                2,
                            ),
                        }
                    )
        candidates.sort(key=lambda c: c["score"])
        out[f"{cfg['map']}:{cfg['target']}"] = {
            **cfg,
            "hull_min": list(hmin),
            "hull_max": list(hmax),
            "top": candidates[:8],
        }
        print(f"--- {cfg['map']}:{cfg['target']} {len(candidates)}")
        for c in candidates[:4]:
            print(
                f"  ({c['x']},{c['y']}) z={c['z']} mat={c['floor_mat']} "
                f"cam={c['cam_dist']} nearest={c['nearest_dist']} {c['nearest_model']}"
            )
    out_path = ROOT / "reports" / "all_maps_detail_round9_candidates_20261122.json"
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
