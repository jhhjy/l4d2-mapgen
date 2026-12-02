# -*- coding: utf-8 -*-
"""第十批候选落点：海岛营地烧烤架/垃圾桶、农场烧烤架。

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
        "map": "island_c1",
        "anchor": (1450, 260, 700),
        "camera": (1400, -20, 800),
        "yaw": 60,
        "model": "models/props_interiors/bbq_grill.mdl",
        "target": "i1_detail_grill",
        "range": 90,
    },
    {
        "map": "island_c2",
        "anchor": (-1900, -1800, 1212),
        "camera": (-1650, -1700, 1320),
        "yaw": 190,
        "model": "models/props_interiors/trashcan01.mdl",
        "target": "i2_detail_trashcan",
        "range": 90,
    },
    {
        "map": "wheat_c1",
        "anchor": (2450, 1100, 520),
        "camera": (2740, 1045, 620),
        "yaw": 170,
        "model": "models/props_interiors/bbq_grill.mdl",
        "target": "wheat_detail_grill",
        "range": 90,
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
                        }
                    )
        # 优先离现有道具 150 左右的点：既不挤在一起，也不孤立。
        candidates.sort(key=lambda c: (abs((c["nearest_dist"] or 0) - 150), c["cam_dist"]))
        out[f"{cfg['map']}:{cfg['target']}"] = {
            "map": cfg["map"],
            "anchor": list(ref),
            "camera": list(cfg["camera"]),
            "yaw": cfg["yaw"],
            "model": cfg["model"],
            "target": cfg["target"],
            "range": cfg["range"],
            "hull_min": list(hmin),
            "hull_max": list(hmax),
            "top": candidates[:8],
        }
        print(f"{cfg['map']:15s} {cfg['target']:24s} candidates={len(candidates)}")
    out_path = ROOT / "reports" / "all_maps_detail_round10_candidates_20261123.json"
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

