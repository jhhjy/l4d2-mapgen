# -*- coding: utf-8 -*-
"""第 39 轮：给 11 张战役图各补一个“休息/补给角”小场景。

只做两件事：在已有场景旁边补一张小桌 + 一件配套小物；全部是
prop_dynamic_override / solid=0，不动几何、PVS、nav 和碰撞。
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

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

OUT_CAND = ROOT / "reports" / "all_maps_detail_round39_candidates_20261125.json"
OUT_POINTS = ROOT / "reports" / "all_maps_detail_round39_points_20261125.json"
OUT_PLAN = ROOT / "reports" / "all_maps_detail_plan_round39_20261125.json"

# 与第 38 轮保持同一机位，保证新增物件和旧场景同框。
MAP_CFG = {
    "skyscraper_c1": {
        "bsp": ROOT / "maps/campaign/skyscraper_c1.bsp",
        "vmf": ROOT / "maps/campaign/skyscraper_c1.vmf",
        "seed": (-2050, -1900, 596),
        "camera": (-1650, -1650, 650),
        "yaw": 225,
        "props": [
            ("c1_detail_r39_sidetable", "models/props_interiors/side_table_square.mdl", -220, -180, 0, 70),
            ("c1_detail_r39_newspaper", "models/props/cs_militia/newspaperstack01.mdl", -280, -120, 25, 40),
        ],
        "note": "机场行李角旁边加一张小桌和报纸堆，做旅客等候/放行李的休息角。",
    },
    "skyscraper_c2": {
        "bsp": ROOT / "maps/campaign/skyscraper_c2.bsp",
        "vmf": ROOT / "maps/campaign/skyscraper_c2.vmf",
        "seed": (1750, 2100, 376),
        "camera": (2000, 1250, 540),
        "yaw": 110,
        "props": [
            ("c2_detail_r39_pallet", "models/props_junk/wood_pallet001a.mdl", -230, 100, 15, 65),
            ("c2_detail_r39_bucket", "models/props_junk/metalbucket01a.mdl", -280, 160, 0, 40),
        ],
        "note": "施工角旁边补一只空托盘和金属桶，补足工地收尾的杂物关系。",
    },
    "skyscraper_c3": {
        "bsp": ROOT / "maps/campaign/skyscraper_c3.bsp",
        "vmf": ROOT / "maps/campaign/skyscraper_c3.vmf",
        "seed": (1600, 2050, 380),
        "camera": (2000, 1250, 540),
        "yaw": 123,
        "props": [
            ("c3_detail_r39_box", "models/props_junk/cardboard_box04.mdl", -230, 120, 30, 45),
            ("c3_detail_r39_trash", "models/props_street/trashbin01.mdl", -290, 180, 0, 60),
        ],
        "note": "废弃店面角旁补一只纸箱和垃圾桶，和购物车、托盘形成收尾堆。",
    },
    "metro_c1": {
        "bsp": ROOT / "maps/campaign/metro_c1.bsp",
        "vmf": ROOT / "maps/campaign/metro_c1.vmf",
        "seed": (-1200, -1150, -670),
        "camera": (-950, -1120, -660),
        "yaw": 205,
        "props": [
            ("m1_detail_r39_sidetable", "models/props_interiors/side_table_square.mdl", -230, 70, 0, 65),
            ("m1_detail_r39_newspaper", "models/props/cs_militia/newspaperstack01.mdl", -300, 130, 30, 40),
        ],
        "note": "站台保洁角旁补一张边桌和报纸堆，做候车遗留物。",
    },
    "metro_c2": {
        "bsp": ROOT / "maps/campaign/metro_c2.bsp",
        "vmf": ROOT / "maps/campaign/metro_c2.vmf",
        "seed": (-2700, 400, -670),
        "camera": (-2950, 450, -610),
        "yaw": 0,
        "props": [
            ("m2_detail_r39_newspaper", "models/props/cs_militia/newspaperstack01.mdl", 200, -60, 45, 40),
            ("m2_detail_r39_box", "models/props_junk/cardboard_box04.mdl", 260, 0, 20, 45),
        ],
        "note": "报刊角旁补第二摞报纸和纸箱，让候车区更像有人停留过。",
    },
    "metro_c3": {
        "bsp": ROOT / "maps/campaign/metro_c3.bsp",
        "vmf": ROOT / "maps/campaign/metro_c3.vmf",
        "seed": (-2700, 350, -670),
        "camera": (-3100, 330, -610),
        "yaw": 5,
        "props": [
            ("m3_detail_r39_pallet", "models/props_junk/wood_pallet001a.mdl", 220, 60, 10, 65),
            ("m3_detail_r39_bucket", "models/props_junk/metalbucket01a.mdl", 280, 120, 0, 40),
        ],
        "note": "站台杂物角旁补木托盘和金属桶，和推车、纸箱构成一组。",
    },
    "maze_alone": {
        "bsp": ROOT / "maps/maze_alone.bsp",
        "vmf": ROOT / "maps/maze_alone.vmf",
        "seed": (1950, 2200, 0),
        "camera": (1552, 2250, 80),
        "yaw": -16,
        "props": [
            ("maze_detail_r39_pallet", "models/props_junk/wood_pallet001a.mdl", 250, 70, 15, 65),
            ("maze_detail_r39_trash", "models/props_street/trashbin01.mdl", 310, 130, 0, 60),
        ],
        "note": "后巷垃圾角旁补空托盘和垃圾桶，增加堆叠层次。",
    },
    "island_c1": {
        "bsp": ROOT / "maps/campaign/island_c1.bsp",
        "vmf": ROOT / "maps/campaign/island_c1.vmf",
        "seed": (1500, 270, 690),
        "camera": (1500, 0, 820),
        "yaw": 85,
        "props": [
            ("i1_detail_r39_table", "models/props_interiors/table_folding.mdl", 0, 250, 0, 70),
            ("i1_detail_r39_jug", "models/props_urban/plastic_water_jug001.mdl", 80, 310, 0, 40),
        ],
        "note": "营地渔获角旁补一张折叠桌和水桶，做分鱼/做饭的操作台。",
    },
    "island_c2": {
        "bsp": ROOT / "maps/campaign/island_c2.bsp",
        "vmf": ROOT / "maps/campaign/island_c2.vmf",
        "seed": (-1850, -2000, 1225),
        "camera": (-1600, -1700, 1360),
        "yaw": 245,
        "props": [
            ("i2_detail_r39_table", "models/props_interiors/table_folding.mdl", -220, -220, 0, 70),
            ("i2_detail_r39_jug", "models/props_urban/plastic_water_jug001.mdl", -300, -280, 0, 40),
        ],
        "note": "营地渔获角旁补一张折叠桌和水桶，和渔网、浮标同框。",
    },
    "island_c3": {
        "bsp": ROOT / "maps/campaign/island_c3.bsp",
        "vmf": ROOT / "maps/campaign/island_c3.vmf",
        "seed": (2000, 1750, 860),
        "camera": (2050, 1500, 1000),
        "yaw": 106,
        "props": [
            ("i3_detail_r39_table", "models/props_interiors/table_folding.mdl", -80, 250, 0, 70),
            ("i3_detail_r39_jug", "models/props_urban/plastic_water_jug001.mdl", -160, 320, 0, 40),
        ],
        "note": "码头营地旁补折叠桌和水桶，做靠岸后的补给角。",
    },
    "wheat_c1": {
        "bsp": ROOT / "maps/campaign/wheat_c1.bsp",
        "vmf": Path(r"C:\Users\<user>\Documents\agent-workspace\maps\campaign\wheat_c1.vmf"),
        "seed": (2700, 1450, 527),
        "camera": (2740, 1045, 540),
        "yaw": 95,
        "props": [
            ("wheat_detail_r39_table", "models/props_interiors/table_picnic.mdl", -80, 250, 0, 75),
            ("wheat_detail_r39_jug", "models/props_urban/plastic_water_jug001.mdl", -160, 320, 0, 40),
        ],
        "note": "农场机具角旁补一张户外 picnic 桌和水桶，做机修/喝水的生活角。",
    },
}


def rotated_half(hmin, hmax, yaw: float):
    """按 yaw 计算模型水平包围盒，保守覆盖旋转后的四角。"""
    hx = max(abs(hmin[0]), abs(hmax[0])) + 3
    hy = max(abs(hmin[1]), abs(hmax[1])) + 3
    t = math.radians(yaw)
    c, s = abs(math.cos(t)), abs(math.sin(t))
    return hx * c + hy * s, hx * s + hy * c


def try_point(bsp, props, model, hmin, hmax, x, y, ref_z, yaw, min_dist, placed, camera, cam_yaw, z_tol):
    """检查候选落点；通过则返回落点信息。"""
    floor = find_floor(bsp, x, y, ref_z + 700, ref_z - 20)
    if floor is None:
        return None
    floor_z, mat = floor
    if abs(floor_z - ref_z) > z_tol:
        return None
    z_model = floor_z - hmin[2] + 0.5
    half_x, half_y = rotated_half(hmin, hmax, yaw)
    for sx in (-1, 0, 1):
        for sy in (-1, 0, 1):
            for dz in (20, 55, 95):
                if solid_at(bsp, x + sx * half_x, y + sy * half_y, z_model + dz):
                    return None
    for px, py, pz, _pm, _pc in props:
        if abs(pz - floor_z) > 160:
            continue
        if math.hypot(px - x, py - y) < min_dist:
            return None
    for px, py, _t in placed:
        if math.hypot(px - x, py - y) < max(24, min_dist * 0.8):
            return None
    target = (x, y, z_model + 30)
    if not fov_ok((camera[0], camera[1], camera[2] + 64), cam_yaw, target):
        return None
    cam_dist = math.dist((camera[0], camera[1], camera[2] + 64), target)
    if not (100 <= cam_dist <= 1200):
        return None
    los = line_of_sight(bsp, (camera[0], camera[1], camera[2] + 64), target)
    return {
        "x": round(x, 2), "y": round(y, 2),
        "floor_z": round(floor_z, 2), "z": round(z_model, 2),
        "floor_mat": mat, "cam_dist": round(cam_dist, 1), "los": los,
        "half": [round(half_x, 1), round(half_y, 1)],
    }


def main() -> int:
    out_c, out_p, plan = {}, {}, {"batch": 39, "date": "2026-11-25", "maps": {}}
    for map_name, cfg in MAP_CFG.items():
        bsp = BSP(cfg["bsp"])
        props = existing_props(cfg["bsp"])
        placed = []
        pts = []
        sx, sy, sz = cfg["seed"]
        print(f"\n## {map_name}  seed={cfg['seed']}")
        for target, model, dx, dy, yaw, min_dist in cfg["props"]:
            hmin, hmax = model_hull(model)
            cands = []
            for radius in range(0, 161, 20):
                for ax in range(-radius, radius + 1, 20):
                    for ay in range(-radius, radius + 1, 20):
                        if radius and max(abs(ax), abs(ay)) != radius:
                            continue
                        x, y = sx + dx + ax, sy + dy + ay
                        c = try_point(bsp, props, model, hmin, hmax, x, y, sz, yaw, min_dist, placed, cfg["camera"], cfg["yaw"], 70 if map_name.startswith("island") else 35)
                        if c:
                            c["score"] = round(math.hypot(ax, ay) + (0 if c["los"] else 25), 2)
                            cands.append(c)
                if cands:
                    break
            if not cands:
                print(f"  [FAIL] {target:24s} {model}")
                continue
            cands.sort(key=lambda c: (not c["los"], c["score"]))
            best = cands[0]
            placed.append((best["x"], best["y"], target))
            pts.append({
                "target": target, "model": model, "x": best["x"], "y": best["y"], "z": best["z"],
                "yaw": yaw, "floor_z": best["floor_z"], "floor_mat": best["floor_mat"],
                "los": best["los"], "cam_dist": best["cam_dist"],
            })
            out_c[f"{map_name}:{target}"] = {
                "map": map_name, "target": target, "model": model,
                "camera": list(cfg["camera"]), "yaw": cfg["yaw"],
                "hull_min": list(hmin), "hull_max": list(hmax),
                "top": cands[:5],
            }
            print(f"  {target:24s} ({best['x']:.0f},{best['y']:.0f}) z={best['z']:.1f} mat={best['floor_mat']} los={best['los']} cam={best['cam_dist']}")
        out_p[map_name] = {
            "bsp": str(cfg["bsp"]), "vmf": str(cfg["vmf"]),
            "camera": list(cfg["camera"]), "yaw": cfg["yaw"], "add": pts,
        }
        plan["maps"][map_name] = {
            "vmf": str(cfg["vmf"]), "bsp": str(cfg["bsp"]),
            "camera": {"pos": " ".join(str(v) for v in cfg["camera"]), "yaw": cfg["yaw"], "pitch": 18},
            "add": [
                {
                    "target": p["target"], "classname": "prop_dynamic_override",
                    "model": p["model"], "x": p["x"], "y": p["y"], "z": p["z"], "yaw": p["yaw"],
                    "note": cfg["note"],
                }
                for p in pts
            ],
        }
        print(f"  TOTAL {len(pts)}/{len(cfg['props'])}")
    OUT_CAND.write_text(json.dumps(out_c, ensure_ascii=False, indent=2), encoding="utf-8")
    OUT_POINTS.write_text(json.dumps(out_p, ensure_ascii=False, indent=2), encoding="utf-8")
    OUT_PLAN.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {OUT_CAND}\n[WRITE] {OUT_POINTS}\n[WRITE] {OUT_PLAN}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
