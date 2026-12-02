# -*- coding: utf-8 -*-
"""第十三批海岛c2帐篷候选扫描：只读 BSP，寻找能容纳 134×137 闭篷帐篷的空地。"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from plan_round7 import (  # noqa: E402
    ROOT,
    BSP,
    existing_props,
    find_floor,
    fov_ok,
    line_of_sight,
    model_hull,
    solid_at,
)

MAP = "island_c2"
BSP_PATH = ROOT / "maps" / "campaign" / f"{MAP}.bsp"
MODEL = "models/props_misc/fairground_tent_closed.mdl"
ANCHOR = (-1700, -1750, 1212)
CAMERA = (-1450, -1600, 1340)
YAW = 225
RANGE = 220
OUT = ROOT / "reports" / "all_maps_detail_round13_tent_candidates_20261123.json"


def main() -> int:
    bsp_path = BSP_PATH
    bsp = BSP(bsp_path)
    props = existing_props(bsp_path)
    hmin, hmax = model_hull(MODEL)
    half = max(abs(v) for v in (*hmin, *hmax)) + 4
    ref = ANCHOR
    candidates = []
    for ix in range(-RANGE, RANGE + 1, 10):
        for iy in range(-RANGE, RANGE + 1, 10):
            x = ref[0] + ix
            y = ref[1] + iy
            floor = find_floor(bsp, x, y, ref[2] + 900, ref[2])
            if floor is None or abs(floor[0] - ref[2]) > 160:
                continue
            floor_z, mat = floor
            z_model = floor_z - hmin[2] + 0.5
            # 四角 + 四边中点，z+4 与 z+20 各查一次，避免大件帐篷跨到坡边。
            offsets = [(-half, -half), (half, -half), (-half, half), (half, half),
                       (0, -half), (0, half), (-half, 0), (half, 0)]
            bad = False
            for ox, oy in offsets:
                if solid_at(bsp, x + ox, y + oy, z_model + 4) or solid_at(
                    bsp, x + ox, y + oy, z_model + 20
                ):
                    bad = True
                    break
            if bad:
                continue
            if solid_at(bsp, x, y, z_model + 4):
                continue
            nearest = None
            for px, py, pz, pm, _pc in props:
                if abs(pz - floor_z) > 160:
                    continue
                dist = math.hypot(px - x, py - y)
                if nearest is None or dist < nearest[0]:
                    nearest = (dist, pm)
            if nearest is None or not (95 <= nearest[0] <= 260):
                continue
            target = (x, y, z_model + 30)
            if not line_of_sight(bsp, CAMERA, target):
                continue
            if not fov_ok(CAMERA, YAW, target):
                continue
            cam_dist = math.sqrt(
                (target[0] - CAMERA[0]) ** 2
                + (target[1] - CAMERA[1]) ** 2
                + (target[2] - CAMERA[2]) ** 2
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
    candidates.sort(key=lambda c: (abs((c["nearest_dist"] or 0) - 150), c["cam_dist"]))
    print(f"tent candidates={len(candidates)}")
    for c in candidates[:15]:
        print(
            f"  ({c['x']},{c['y']}) z={c['z']} mat={c['floor_mat']} "
            f"cam={c['cam_dist']} nearest={c['nearest_dist']} {c['nearest_model']}"
        )
    OUT.write_text(
        json.dumps(
            {
                "map": MAP,
                "model": MODEL,
                "anchor": list(ANCHOR),
                "camera": list(CAMERA),
                "yaw": YAW,
                "hull_min": list(hmin),
                "hull_max": list(hmax),
                "top": candidates[:20],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"[WRITE] {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
