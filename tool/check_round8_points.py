# -*- coding: utf-8 -*-
"""第八批手选点复校验：只检查 9 个新增小件。

c1 的报刊架是“替换旧卡座并移位”，单独由 replace_round8_c1_newsstand.py
校验，不在这里和旧实体自身比距离。
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import plan_round7 as r7
from plan_round8 import bad_floor_material

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")

POINTS = [
    # map, target, model, x, y, z_model, camera, yaw, model_yaw
    ("skyscraper_c2", "c2_detail_mailbox", "models/props_street/mail_dropbox.mdl", 1820, 2180, 356.6, (1950, 2000, 420), 110, 120),
    ("skyscraper_c3", "c3_detail_cart", "models/props_urban/shopping_cart001.mdl", 1740, 1660, 382.4, (2000, 1250, 540), 123, 60),
    ("metro_c1", "m1_detail_pizzabox", "models/props_fairgrounds/garbage_pizza_box.mdl", -1210, -1310, -747.3, (-1050, -1250, -660), 205, 25),
    ("metro_c2", "m2_detail_newspaper", "models/props/cs_militia/newspaperstack01.mdl", -2660, 350, -670.3, (-2950, 450, -610), 0, 15),
    ("metro_c3", "m3_detail_cups", "models/props_interiors/styrofoam_cups.mdl", -2950, 360, -656.6, (-3100, 330, -610), 5, 0),
    ("island_c1", "i1_detail_cart", "models/props_fairgrounds/metal_cart.mdl", 1640, 460, 640.8, (1500, 50, 800), 37, 45),
    ("island_c2", "i2_detail_chair", "models/props_urban/plastic_chair001.mdl", -1600, -1890, 1211.4, (-1600, -1700, 1360), 245, 180),
    ("island_c3", "i3_detail_chair", "models/props_urban/plastic_chair001.mdl", 1980, 1680, 855.8, (2050, 1500, 1000), 106, 0),
    ("wheat_c1", "wheat_detail_cart", "models/props_fairgrounds/metal_cart.mdl", 2600, 1360, 519.5, (2740, 1045, 540), 100, 90),
]

BSP = {}


def main() -> int:
    out = []
    errors = 0
    for map_name, target, model, x, y, z, camera, yaw, model_yaw in POINTS:
        bsp_path = (ROOT / "maps/maze_alone.bsp") if map_name == "maze_alone" else (ROOT / "maps/campaign" / f"{map_name}.bsp")
        if map_name not in BSP:
            BSP[map_name] = r7.BSP(bsp_path)
        bsp = BSP[map_name]
        props = r7.existing_props(bsp_path)
        hmin, hmax = r7.model_hull(model)
        half_x = max(abs(hmin[0]), abs(hmax[0])) + 4
        half_y = max(abs(hmin[1]), abs(hmax[1])) + 4
        # 模型 origin z = floor - hull_min_z + 0.5，因此反推地面高度。
        ref_floor = z + hmin[2] - 0.5
        floor = r7.find_floor(bsp, x, y, ref_floor + 500, ref_floor)
        floor_z, mat = floor if floor else (None, None)
        # 若命中墙顶/天花板，从锚点稍下重新打一次。
        if mat is not None and bad_floor_material(mat):
            floor = r7.find_floor(bsp, x, y, ref_floor - 20, ref_floor)
            floor_z, mat = floor if floor else (None, None)
        floor_ok = floor_z is not None and abs(floor_z - ref_floor) <= 2.0
        z_match = abs(z - (floor_z - hmin[2] + 0.5)) <= 2.0 if floor_z is not None else False
        corners = [(x, y)]
        for sx in (-1, 1):
            for sy in (-1, 1):
                corners.append((x + sx * half_x, y + sy * half_y))
        corners_ok = all(not r7.solid_at(bsp, sx, sy, z + 30) for sx, sy in corners)
        center_ok = not r7.solid_at(bsp, x, y, z + 5)
        los = r7.line_of_sight(bsp, camera, (x, y, z + 40))
        fov = r7.fov_ok(camera, yaw, (x, y, z + 40))
        nearest = None
        for px, py, pz, pm, _pc in props:
            if abs(pz - floor_z) > 160:
                continue
            dist = math.hypot(px - x, py - y)
            if nearest is None or dist < nearest[0]:
                nearest = (dist, pm)
        new_dist = None
        for other in out:
            if other["map"] != map_name:
                continue
            d = math.hypot(other["x"] - x, other["y"] - y)
            if new_dist is None or d < new_dist[0]:
                new_dist = (d, other["target"])
        ok = (
            all([floor_ok, z_match, corners_ok, center_ok, los, fov])
            and nearest is not None
            and nearest[0] >= 65
            and (new_dist is None or new_dist[0] >= 65)
        )
        if not ok:
            errors += 1
        row = {
            "map": map_name,
            "target": target,
            "model": model,
            "x": x,
            "y": y,
            "z": z,
            "yaw": model_yaw,
            "floor_z": None if floor_z is None else round(floor_z, 2),
            "floor_mat": mat,
            "floor_ok": floor_ok,
            "z_match": z_match,
            "corners_ok": corners_ok,
            "center_ok": center_ok,
            "los": los,
            "fov": fov,
            "nearest_dist": None if nearest is None else round(nearest[0], 1),
            "nearest_model": None if nearest is None else nearest[1],
            "new_dist": None if new_dist is None else round(new_dist[0], 1),
            "new_target": None if new_dist is None else new_dist[1],
            "ok": ok,
        }
        out.append(row)
        print(
            f"{'OK ' if ok else 'FAIL'} {map_name:14s} {target:22s} "
            f"floor={floor_z} mat={mat} near={row['nearest_dist']} "
            f"new={row['new_dist']} los={los} fov={fov}"
        )

    report = {
        "generated_at": "2026-11-22T23:05:00+08:00",
        "mode": "round8 point check",
        "total": len(out),
        "ok": sum(1 for r in out if r["ok"]),
        "errors": errors,
        "points": out,
    }
    p = ROOT / "reports" / "all_maps_detail_round8_points_20261122.json"
    p.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {p}")
    return 0 if errors == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
