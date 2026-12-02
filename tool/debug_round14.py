# -*- coding: utf-8 -*-
"""只读诊断：统计第十四批候选被哪一步过滤掉。"""
from __future__ import annotations

import math
from pathlib import Path

from plan_round7 import ROOT, BSP, existing_props, find_floor, fov_ok, line_of_sight, model_hull, solid_at

CASES = [
    ("skyscraper_c2", (1750, 2350, 376), (2000, 1250, 540), 110,
     "models/props_unique/airport/luggage2.mdl"),
    ("skyscraper_c3", (1550, 2300, 380), (2000, 1250, 540), 123,
     "models/props_unique/airport/luggage4.mdl"),
]


def main() -> int:
    for map_name, ref, cam, yaw, model in CASES:
        bsp_path = ROOT / "maps" / "campaign" / f"{map_name}.bsp"
        bsp = BSP(bsp_path)
        props = existing_props(bsp_path)
        hmin, hmax = model_hull(model)
        half = max(abs(v) for v in (*hmin, *hmax)) + 4
        counts = {}
        examples = []

        def bump(reason):
            counts[reason] = counts.get(reason, 0) + 1

        for ix in range(-180, 181, 10):
            for iy in range(-180, 181, 10):
                x, y = ref[0] + ix, ref[1] + iy
                floor = find_floor(bsp, x, y, ref[2] + 900, ref[2])
                if floor is None or abs(floor[0] - ref[2]) > 160:
                    bump("floor")
                    continue
                floor_z, mat = floor
                z_model = floor_z - hmin[2] + 0.5
                bad = False
                for sx in (-1, 1):
                    for sy in (-1, 1):
                        if solid_at(bsp, x + sx * half, y + sy * half, z_model + 4) or solid_at(
                            bsp, x + sx * half, y + sy * half, z_model + 20
                        ):
                            bad = True
                    if bad:
                        break
                if bad:
                    bump("corners")
                    continue
                if solid_at(bsp, x, y, z_model + 4):
                    bump("center")
                    continue
                nearest = None
                for px, py, pz, pm, _pc in props:
                    if abs(pz - floor_z) > 160:
                        continue
                    dist = math.hypot(px - x, py - y)
                    if nearest is None or dist < nearest[0]:
                        nearest = (dist, pm)
                if nearest and not (70 <= nearest[0] <= 230):
                    bump("nearest")
                    if len(examples) < 6:
                        examples.append((x, y, floor_z, mat, nearest, "nearest"))
                    continue
                target = (x, y, z_model + 20)
                if not line_of_sight(bsp, cam, target):
                    bump("los")
                    if len(examples) < 6:
                        examples.append((x, y, floor_z, mat, nearest, "los"))
                    continue
                if not fov_ok(cam, yaw, target):
                    bump("fov")
                    if len(examples) < 6:
                        examples.append((x, y, floor_z, mat, nearest, "fov"))
                    continue
                cam_dist = math.sqrt(sum((target[i] - cam[i]) ** 2 for i in range(3)))
                if not (120 <= cam_dist <= 700):
                    bump("camdist")
                    continue
                bump("ok")
        print(f"\n{map_name}: {counts}")
        for e in examples:
            print("  ", e)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
