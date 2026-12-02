# -*- coding: utf-8 -*-
"""第七批手选点复校验：贴地、四角、视线、FOV、最近道具、新件间距。"""
from __future__ import annotations

import json
import math
from pathlib import Path

import plan_round7 as r7

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")

POINTS = [
    # map, target, model, x, y, z_model, camera, yaw, model_yaw
    ("skyscraper_c1", "c1_detail_newsstand", "models/props_downtown/booth01.mdl", -2380, -2040, 596.0, (-2500, -2200, 700), 19, 12),
    ("skyscraper_c1", "c1_detail_crate", "models/props_junk/wood_crate002a.mdl", -2340, -2110, 616.5, (-2500, -2200, 700), 19, 38),
    ("skyscraper_c2", "c2_detail_barrel", "models/props_fairgrounds/traffic_barrel.mdl", 1730, 2230, 378.0, (2000, 1250, 540), 110, 15),
    ("skyscraper_c2", "c2_detail_drum", "models/props_urban/oil_drum001.mdl", 1650, 2150, 377.5, (2000, 1250, 540), 110, 20),
    ("skyscraper_c3", "c3_detail_crate", "models/props_junk/wood_crate002a.mdl", 1730, 1750, 401.5, (2000, 1250, 540), 123, 12),
    ("skyscraper_c3", "c3_detail_barrel", "models/props_fairgrounds/traffic_barrel.mdl", 1640, 1690, 382.0, (2000, 1250, 540), 123, 10),
    ("metro_c1", "m1_detail_drum", "models/props_urban/oil_drum001.mdl", -1080, -1130, -664.5, (-950, -1120, -660), 205, 0),
    ("metro_c1", "m1_detail_crate2", "models/props_junk/wood_crate002a.mdl", -1150, -1100, -650.5, (-950, -1120, -660), 205, 22),
    ("metro_c2", "m2_detail_barrel", "models/props_fairgrounds/traffic_barrel.mdl", -2820, 430, -670.0, (-2950, 450, -610), 0, 0),
    ("metro_c2", "m2_detail_can", "models/props_urban/garbage_can002.mdl", -2550, 220, -670.5, (-2950, 450, -610), 0, 0),
    ("metro_c3", "m3_detail_drum", "models/props_urban/oil_drum001.mdl", -2870, 420, -670.5, (-3100, 330, -610), 5, 0),
    ("metro_c3", "m3_detail_staticcrate", "models/props_crates/static_crate_40.mdl", -2800, 220, -766.5, (-3100, 330, -610), 5, 0),
    ("maze_alone", "maze_detail_pile", "models/props_fairgrounds/garbage_pile01.mdl", 1750, 2150, 0.6, (1552, 2250, 80), -16, 10),
    ("maze_alone", "maze_detail_crate2", "models/props_junk/wood_crate002a.mdl", 1850, 2250, 21.5, (1552, 2250, 80), -16, 30),
    ("island_c1", "i1_detail_drum", "models/props_urban/oil_drum001.mdl", 1660, 220, 692.7, (1500, 50, 800), 37, 0),
    ("island_c1", "i1_detail_crate2", "models/props_junk/wood_crate002a.mdl", 1680, 370, 683.0, (1500, 50, 800), 37, 20),
    ("island_c2", "i2_detail_fire", "models/props_junk/barrel_fire.mdl", -1700, -1890, 1213.2, (-1600, -1700, 1360), 245, 0),
    ("island_c2", "i2_detail_drum", "models/props_urban/oil_drum001.mdl", -1850, -2000, 1220.1, (-1600, -1700, 1360), 245, 10),
    ("island_c3", "i3_detail_fire", "models/props_junk/barrel_fire.mdl", 2080, 1680, 861.9, (2050, 1500, 1000), 106, 0),
    ("island_c3", "i3_detail_can", "models/props_urban/garbage_can002.mdl", 2150, 1850, 868.9, (2050, 1500, 1000), 106, 0),
    ("wheat_c1", "wheat_detail_barrel", "models/props_fairgrounds/traffic_barrel.mdl", 2700, 1190, 523.0, (2740, 1045, 540), 69, 0),
    ("wheat_c1", "wheat_detail_crate", "models/props_junk/wood_crate002a.mdl", 2720, 1410, 540.5, (2740, 1045, 540), 69, 25),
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
        ok = all([floor_ok, z_match, corners_ok, center_ok, los, fov]) and nearest is not None and nearest[0] >= 65 and (new_dist is None or new_dist[0] >= 65)
        if not ok:
            errors += 1
        row = {
            "map": map_name,
            "target": target,
            "model": model,
            "x": x, "y": y, "z": z, "yaw": model_yaw,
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
        print(f"{'OK ' if ok else 'FAIL'} {map_name:14s} {target:22s} floor={floor_z} mat={mat} "
              f"near={row['nearest_dist']} new={row['new_dist']} los={los} fov={fov}")

    report = {
        "generated_at": "2026-11-22T22:30:00+08:00",
        "mode": "round7 point check",
        "total": len(out),
        "ok": sum(1 for r in out if r["ok"]),
        "errors": errors,
        "points": out,
    }
    p = ROOT / "reports" / "all_maps_detail_round7_points_20261122.json"
    p.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {p}")
    return 0 if errors == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
