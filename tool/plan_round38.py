# -*- coding: utf-8 -*-
"""第 38 轮：给 11 张战役图补“场景化现实细节”。

和前面几轮不同，这轮不再随机撒箱子，而是按现实里会成组出现的场景来布：
机场行李车/行李/排队柱、街边施工围挡/锥桶/钢筋、站台保洁梯/漆桶/纸屑、
营地渔网/浮标/漂流木、农场拖拉机/干草/独轮车。每个落点仍做贴地、
包围盒不嵌墙、与旧道具保持距离、机位可见性校验。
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

OUT_CAND = ROOT / "reports" / "all_maps_detail_round38_candidates_20261124.json"
OUT_POINTS = ROOT / "reports" / "all_maps_detail_round38_points_20261124.json"

# 同一层容差：地铁站台有多层，必须锁在同一层；海岛营地允许坡地高差。
Z_TOL = {
    "skyscraper_c1": 35, "skyscraper_c2": 35, "skyscraper_c3": 35,
    "metro_c1": 45, "metro_c2": 45, "metro_c3": 45,
    "maze_alone": 25,
    "island_c1": 70, "island_c2": 70, "island_c3": 70,
    "wheat_c1": 30,
}

# 每张图一个“场景中心”。camera/yaw 沿用前几轮验证过的机位方向。
MAP_CFG = {
    "skyscraper_c1": {
        "bsp": ROOT / "maps/campaign/skyscraper_c1.bsp",
        "vmf": ROOT / "maps/campaign/skyscraper_c1.vmf",
        "seed": (-2050, -1900, 596),
        "camera": (-1650, -1650, 650),
        "yaw": 225,
        "props": [
            ("c1_detail_baggagecart", "models/props_interiors/hotel_cart.mdl", 90, 60, 90, 45),
            ("c1_detail_bag1", "models/props_unique/airport/luggage1.mdl", 160, 10, 20, 45),
            ("c1_detail_bag2", "models/props_unique/airport/luggage3.mdl", 190, -60, 70, 45),
            ("c1_detail_queue1", "models/props_unique/airport/line_post.mdl", -60, 120, 0, 40),
            ("c1_detail_queue2", "models/props_unique/airport/line_post.mdl", -60, 180, 0, 40),
            ("c1_detail_pizzabox", "models/props_junk/garbage_pizzabox01a.mdl", 40, -100, 12, 20),
        ],
    },
    "skyscraper_c2": {
        "bsp": ROOT / "maps/campaign/skyscraper_c2.bsp",
        "vmf": ROOT / "maps/campaign/skyscraper_c2.vmf",
        "seed": (1750, 2100, 376),
        "camera": (2000, 1250, 540),
        "yaw": 110,
        "props": [
            ("c2_detail_barrier1", "models/props_fortifications/concrete_barrier001_128_reference.mdl", -120, -150, 15, 45),
            ("c2_detail_barrier2", "models/props_fortifications/concrete_barrier001_128_reference.mdl", -120, -280, 15, 45),
            ("c2_detail_cone1", "models/props_fortifications/orange_cone001_reference.mdl", -20, -180, 0, 25),
            ("c2_detail_cone2", "models/props_fortifications/orange_cone001_reference.mdl", 30, -250, 0, 25),
            ("c2_detail_rebar", "models/props_debris/rebar_cluster001a.mdl", 80, -170, 20, 40),
            ("c2_detail_spraycan", "models/props_junk/garbage_spraypaintcan01a_fullsheet.mdl", -50, -230, 0, 18),
        ],
    },
    "skyscraper_c3": {
        "bsp": ROOT / "maps/campaign/skyscraper_c3.bsp",
        "vmf": ROOT / "maps/campaign/skyscraper_c3.vmf",
        "seed": (1600, 2050, 380),
        "camera": (2000, 1250, 540),
        "yaw": 123,
        "props": [
            ("c3_detail_cart1", "models/props_urban/shopping_cart001.mdl", -120, -100, 30, 45),
            ("c3_detail_cart2", "models/props_urban/shopping_cart001.mdl", -140, -180, 30, 45),
            ("c3_detail_boxes1", "models/props_junk/cardboard_box04.mdl", 60, -100, 0, 35),
            ("c3_detail_boxes2", "models/props_junk/cardboard_box05.mdl", 100, -50, 45, 35),
            ("c3_detail_palletchunk", "models/props_junk/wood_pallet001a_chunka.mdl", -30, -200, 12, 30),
            ("c3_detail_pizzabox", "models/props_junk/garbage_pizzabox01a.mdl", 120, -130, 0, 18),
        ],
    },
    "metro_c1": {
        "bsp": ROOT / "maps/campaign/metro_c1.bsp",
        "vmf": ROOT / "maps/campaign/metro_c1.vmf",
        "seed": (-1200, -1150, -670),
        "camera": (-950, -1120, -660),
        "yaw": 205,
        "props": [
            ("m1_detail_maintladder", "models/props_c17/metalladder001.mdl", -80, -60, 0, 45),
            ("m1_detail_paintbucket", "models/props_debris/paintbucket01.mdl", -40, -100, 0, 22),
            ("m1_detail_floorrubble", "models/props_debris/floor_rubble1.mdl", 80, -80, 0, 25),
            ("m1_detail_box04", "models/props_junk/cardboard_box04.mdl", 120, -30, 0, 30),
            ("m1_detail_coffeecup", "models/props_junk/garbage_coffeecup01a_fullsheet.mdl", 30, -80, 0, 18),
            ("m1_detail_toolbucket", "models/props_interiors/bucket_tools02.mdl", 60, -140, 0, 25),
        ],
    },
    "metro_c2": {
        "bsp": ROOT / "maps/campaign/metro_c2.bsp",
        "vmf": ROOT / "maps/campaign/metro_c2.vmf",
        "seed": (-2700, 400, -670),
        "camera": (-2950, 450, -610),
        "yaw": 0,
        "props": [
            ("m2_detail_bagcart2", "models/props_interiors/hotel_cart.mdl", -80, -40, 0, 45),
            ("m2_detail_bag4", "models/props_unique/airport/luggage4.mdl", -150, 0, 45, 40),
            ("m2_detail_bag2", "models/props_unique/airport/luggage2.mdl", -180, -80, 115, 40),
            ("m2_detail_queue1", "models/props_unique/airport/line_post.mdl", 60, -80, 0, 35),
            ("m2_detail_queue2", "models/props_unique/airport/line_post.mdl", 60, -140, 0, 35),
            ("m2_detail_coffeecup", "models/props_junk/garbage_coffeecup01a_fullsheet.mdl", -100, -100, 0, 18),
        ],
    },
    "metro_c3": {
        "bsp": ROOT / "maps/campaign/metro_c3.bsp",
        "vmf": ROOT / "maps/campaign/metro_c3.vmf",
        "seed": (-2700, 350, -670),
        "camera": (-3100, 330, -610),
        "yaw": 5,
        "props": [
            ("m3_detail_metalcart2", "models/props_fairgrounds/metal_cart2.mdl", -80, -60, 0, 45),
            ("m3_detail_box07", "models/props_junk/cardboard_box07.mdl", 40, -80, 0, 35),
            ("m3_detail_watercooler", "models/props_interiors/water_cooler.mdl", 90, -30, 0, 40),
            ("m3_detail_trashbin2", "models/props_street/trashbin01.mdl", 130, -90, 0, 35),
            ("m3_detail_pizzabox", "models/props_junk/garbage_pizzabox01a.mdl", -20, -120, 0, 18),
            ("m3_detail_metalbucket", "models/props_junk/metalbucket01a.mdl", 30, -160, 0, 20),
        ],
    },
    "maze_alone": {
        "bsp": ROOT / "maps/maze_alone.bsp",
        "vmf": ROOT / "maps/maze_alone.vmf",
        "seed": (1950, 2200, 0),
        "camera": (1552, 2250, 80),
        "yaw": -16,
        "props": [
            ("maze_detail_dumpster2", "models/props_urban/dumpster001.mdl", 100, 40, 0, 50),
            ("maze_detail_tirestack2", "models/props/de_prodigy/tirestack3.mdl", 80, -60, 0, 40),
            ("maze_detail_pallet3", "models/props_junk/wood_pallet001a.mdl", -40, -90, 0, 35),
            ("maze_detail_palletchunk", "models/props_junk/wood_pallet001a_chunka1.mdl", -100, -50, 0, 25),
            ("maze_detail_beercan", "models/props_junk/garbage_beercan01a.mdl", 120, -20, 0, 18),
            ("maze_detail_pizzabox", "models/props_junk/garbage_pizzabox01a.mdl", 40, -120, 0, 18),
        ],
    },
    "island_c1": {
        "bsp": ROOT / "maps/campaign/island_c1.bsp",
        "vmf": ROOT / "maps/campaign/island_c1.vmf",
        "seed": (1500, 270, 690),
        "camera": (1500, 0, 820),
        "yaw": 85,
        "props": [
            ("i1_detail_logpile", "models/props/cs_militia/logpile2.mdl", -140, -80, 0, 50),
            ("i1_detail_fishingnet", "models/props_shacks/fishing_net01.mdl", -200, -20, 0, 40),
            ("i1_detail_buoy", "models/props_urban/buoy001.mdl", -240, 40, 0, 25),
            ("i1_detail_driftwood1", "models/props_debris/wood_chunk04a.mdl", -100, -140, 0, 25),
            ("i1_detail_driftwood2", "models/props_debris/wood_board04a.mdl", -60, -160, 0, 25),
            ("i1_detail_bottle", "models/props_junk/garbage_plasticbottle001a.mdl", -160, 20, 0, 18),
        ],
    },
    "island_c2": {
        "bsp": ROOT / "maps/campaign/island_c2.bsp",
        "vmf": ROOT / "maps/campaign/island_c2.vmf",
        "seed": (-1850, -2000, 1225),
        "camera": (-1600, -1700, 1360),
        "yaw": 245,
        "props": [
            ("i2_detail_logpile", "models/props/cs_militia/logpile2.mdl", -220, -60, 0, 50),
            ("i2_detail_fishingnet", "models/props_shacks/fishing_net01.mdl", -260, -20, 0, 40),
            ("i2_detail_buoy1", "models/props_urban/buoy001.mdl", -180, -120, 0, 25),
            ("i2_detail_buoy2", "models/props_urban/buoy002.mdl", -230, -140, 0, 25),
            ("i2_detail_waterjug", "models/props_urban/plastic_water_jug001.mdl", -120, -80, 0, 25),
            ("i2_detail_bottle", "models/props_junk/garbage_plasticbottle001a.mdl", -200, -160, 0, 18),
        ],
    },
    "island_c3": {
        "bsp": ROOT / "maps/campaign/island_c3.bsp",
        "vmf": ROOT / "maps/campaign/island_c3.vmf",
        "seed": (2000, 1750, 860),
        "camera": (2050, 1500, 1000),
        "yaw": 106,
        "props": [
            ("i3_detail_logpile", "models/props/cs_militia/logpile2.mdl", -140, -100, 0, 50),
            ("i3_detail_waterjug", "models/props_urban/plastic_water_jug001.mdl", 70, -70, 0, 25),
            ("i3_detail_lantern", "models/props_unique/spawn_apartment/lantern.mdl", -40, -60, 0, 20),
            ("i3_detail_fishingnet", "models/props_shacks/fishing_net01.mdl", -180, -40, 0, 40),
            ("i3_detail_buoy", "models/props_urban/buoy002.mdl", -220, -100, 0, 25),
            ("i3_detail_bottle", "models/props_junk/garbage_plasticbottle001a.mdl", 110, -100, 0, 18),
        ],
    },
    "wheat_c1": {
        "bsp": ROOT / "maps/campaign/wheat_c1.bsp",
        "vmf": Path(r"C:\Users\<user>\Documents\agent-workspace\maps\campaign\wheat_c1.vmf"),
        "seed": (2700, 1450, 527),
        "camera": (2740, 1045, 540),
        "yaw": 95,
        "props": [
            ("wheat_detail_tractor2", "models/props_vehicles/tractor01.mdl", -260, -100, 20, 70),
            ("wheat_detail_hay2", "models/props_unique/haybails_single.mdl", -100, -160, 0, 35),
            ("wheat_detail_hay3", "models/props_unique/haybails_single.mdl", -40, -180, 0, 35),
            ("wheat_detail_wheelbarrow", "models/props_junk/wheebarrow01a.mdl", 80, -120, 20, 30),
            ("wheat_detail_waterjug", "models/props_urban/plastic_water_jug001.mdl", 120, -60, 0, 25),
            ("wheat_detail_fence", "models/props_urban/wood_fence001_128.mdl", -180, -200, 0, 40),
        ],
    },
}


def rotated_half(hmin, hmax, yaw: float):
    """按 yaw 计算平面包围盒半宽，保守覆盖旋转后的四角。"""
    hx = max(abs(hmin[0]), abs(hmax[0])) + 3
    hy = max(abs(hmin[1]), abs(hmax[1])) + 3
    t = math.radians(yaw)
    c, s = abs(math.cos(t)), abs(math.sin(t))
    return hx * c + hy * s, hx * s + hy * c


def try_point(bsp, props, model, hmin, hmax, x, y, ref_z, yaw, min_dist, placed, camera, cam_yaw, z_tol):
    """检查一个候选点；通过则返回候选信息。"""
    floor = find_floor(bsp, x, y, ref_z + 700, ref_z)
    if floor is None:
        return None
    floor_z, mat = floor
    # 只接受与场景中心同一层的地面，避免地铁/广场道具跑到下一层月台或台阶上。
    if abs(floor_z - ref_z) > z_tol:
        return None
    z_model = floor_z - hmin[2] + 0.5
    half_x, half_y = rotated_half(hmin, hmax, yaw)
    for sx in (-1, 0, 1):
        for sy in (-1, 0, 1):
            for dz in (24, 60):
                if solid_at(bsp, x + sx * half_x, y + sy * half_y, z_model + dz):
                    return None
    for px, py, pz, _pm, _pc in props:
        if abs(pz - floor_z) > 160:
            continue
        if math.hypot(px - x, py - y) < min_dist:
            return None
    for px, py, _t in placed:
        if math.hypot(px - x, py - y) < max(28, min_dist * 0.8):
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
    out_c, out_p = {}, {}
    for map_name, cfg in MAP_CFG.items():
        bsp = BSP(cfg["bsp"])
        props = existing_props(cfg["bsp"])
        placed = []
        pts = []
        sx, sy, sz = cfg["seed"]
        print(f"\n## {map_name}  seed={cfg['seed']}")
        for target, model, dx, dy, yaw, min_dist in cfg["props"]:
            hmin, hmax = model_hull(model)
            # 先在理想偏移点试；不通过就以理想点为中心做 20u 网格搜索。
            cands = []
            for radius in range(0, 161, 20):
                for ax in range(-radius, radius + 1, 20):
                    for ay in range(-radius, radius + 1, 20):
                        if radius and max(abs(ax), abs(ay)) != radius:
                            continue
                        x, y = sx + dx + ax, sy + dy + ay
                        c = try_point(bsp, props, model, hmin, hmax, x, y, sz, yaw, min_dist, placed, cfg["camera"], cfg["yaw"], Z_TOL[map_name])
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
        print(f"  TOTAL {len(pts)}/{len(cfg['props'])}")
    OUT_CAND.write_text(json.dumps(out_c, ensure_ascii=False, indent=2), encoding="utf-8")
    OUT_POINTS.write_text(json.dumps(out_p, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {OUT_CAND}\n[WRITE] {OUT_POINTS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
