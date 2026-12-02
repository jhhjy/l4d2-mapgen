# -*- coding: utf-8 -*-
"""给 11 张地图规划纯视觉细节落点，校验地面、实心体与现有道具距离。

只读，不改地图。输出 reports/all_maps_detail_plan_20261122.json。
后续安装脚本直接读这份计划，避免手抄坐标。
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from srctools import Vec
from srctools.bsp import BSP
from srctools.const import BSPContents

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")

# 模型包围盒最低点（来自 VPK 内 MDL hull_min），用于把模型底面贴到地面。
MODEL_HULL_MIN = {
    "models/props_vehicles/taxi_city.mdl": -0.644376,
    "models/props_vehicles/cara_82hatchback.mdl": -0.082074,
    "models/props_junk/trashcluster01b.mdl": -7.11635,
    "models/props_junk/trashcluster01a.mdl": -7.11635,
    "models/props_junk/wood_pallet001a.mdl": -6.17955,
    "models/props_junk/plasticcrate01a.mdl": -11.731449,
    "models/props_unique/haybails_single.mdl": -2.574691,
    "models/props_junk/cardboard_box04.mdl": -14.072499,
    "models/props_urban/tire001.mdl": -17.035275,
}

# 每张图：BSP、VMF、射线起点、新增道具。
# 坐标先按相机视野和现有道具分布选，再由脚本重算贴地 z。
MAPS = {
    "skyscraper_c1": {
        "bsp": ROOT / "maps" / "campaign" / "skyscraper_c1.bsp",
        "vmf": ROOT / "maps" / "campaign" / "skyscraper_c1.vmf",
        "z_start": 4000,
        "add": [
            {"target": "c1_detail_trash", "model": "models/props_junk/trashcluster01b.mdl", "x": -2150, "y": -2150, "min_dist": 90},
        ],
    },
    "skyscraper_c2": {
        "bsp": ROOT / "maps" / "campaign" / "skyscraper_c2.bsp",
        "vmf": ROOT / "maps" / "campaign" / "skyscraper_c2.vmf",
        "z_start": 4000,
        "add": [
            {"target": "c2_abandoned_taxi", "model": "models/props_vehicles/taxi_city.mdl", "x": 1600, "y": 1850, "min_dist": 260},
            {"target": "c2_detail_trash", "model": "models/props_junk/trashcluster01b.mdl", "x": 780, "y": 1850, "min_dist": 90},
        ],
    },
    "skyscraper_c3": {
        "bsp": ROOT / "maps" / "campaign" / "skyscraper_c3.bsp",
        "vmf": ROOT / "maps" / "campaign" / "skyscraper_c3.vmf",
        "z_start": 4000,
        "add": [
            {"target": "c3_abandoned_hatch", "model": "models/props_vehicles/cara_82hatchback.mdl", "x": 1450, "y": 1800, "min_dist": 200},
            {"target": "c3_detail_trash", "model": "models/props_junk/trashcluster01b.mdl", "x": 700, "y": 2050, "min_dist": 90},
        ],
    },
    "metro_c1": {
        "bsp": ROOT / "maps" / "campaign" / "metro_c1.bsp",
        "vmf": ROOT / "maps" / "campaign" / "metro_c1.vmf",
        "z_start": -500,
        "add": [
            {"target": "m1_detail_trash", "model": "models/props_junk/trashcluster01b.mdl", "x": -1050, "y": -1250, "min_dist": 90},
        ],
    },
    "metro_c2": {
        "bsp": ROOT / "maps" / "campaign" / "metro_c2.bsp",
        "vmf": ROOT / "maps" / "campaign" / "metro_c2.vmf",
        "z_start": -500,
        "add": [
            {"target": "m2_detail_crate", "model": "models/props_junk/plasticcrate01a.mdl", "x": -2750, "y": 400, "min_dist": 45},
        ],
    },
    "metro_c3": {
        "bsp": ROOT / "maps" / "campaign" / "metro_c3.bsp",
        "vmf": ROOT / "maps" / "campaign" / "metro_c3.vmf",
        "z_start": -500,
        "add": [
            {"target": "m3_detail_crate", "model": "models/props_junk/plasticcrate01a.mdl", "x": -2750, "y": 380, "min_dist": 45},
        ],
    },
    "maze_alone": {
        "bsp": ROOT / "maps" / "maze_alone.bsp",
        "vmf": ROOT / "maps" / "maze_alone.vmf",
        "z_start": 200,
        "add": [
            {"target": "maze_detail_trash", "model": "models/props_junk/trashcluster01a.mdl", "x": 1950, "y": 2250, "min_dist": 90},
            {"target": "maze_detail_pallet", "model": "models/props_junk/wood_pallet001a.mdl", "x": 1900, "y": 2150, "min_dist": 90},
        ],
    },
    "island_c1": {
        "bsp": ROOT / "maps" / "campaign" / "island_c1.bsp",
        "vmf": ROOT / "maps" / "campaign" / "island_c1.vmf",
        "z_start": 4000,
        "add": [
            {"target": "i1_detail_crate", "model": "models/props_junk/plasticcrate01a.mdl", "x": 1850, "y": 250, "min_dist": 80},
        ],
    },
    "island_c2": {
        "bsp": ROOT / "maps" / "campaign" / "island_c2.bsp",
        "vmf": ROOT / "maps" / "campaign" / "island_c2.vmf",
        "z_start": 4000,
        "add": [
            {"target": "i2_detail_pallet", "model": "models/props_junk/wood_pallet001a.mdl", "x": -2000, "y": -2300, "min_dist": 80},
        ],
    },
    "island_c3": {
        "bsp": ROOT / "maps" / "campaign" / "island_c3.bsp",
        "vmf": ROOT / "maps" / "campaign" / "island_c3.vmf",
        "z_start": 4000,
        "add": [
            {"target": "i3_detail_trash", "model": "models/props_junk/trashcluster01b.mdl", "x": 2200, "y": 1900, "min_dist": 80},
        ],
    },
    "wheat_c1": {
        "bsp": ROOT / "maps" / "campaign" / "wheat_c1.bsp",
        "vmf": Path(r"C:\Users\<user>\Documents\agent-workspace\maps\campaign\wheat_c1.vmf"),
        "z_start": 4000,
        "add": [
            {"target": "wheat_detail_hay", "model": "models/props_unique/haybails_single.mdl", "x": 1700, "y": 2900, "min_dist": 90},
            {"target": "wheat_detail_pallet", "model": "models/props_junk/wood_pallet001a.mdl", "x": 2800, "y": 1200, "min_dist": 80},
        ],
    },
}


def face_verts(face):
    """取一个 BSP 面的所有顶点（边端点去重）。"""
    out = []
    for edge in face.edges:
        for vert in (edge.a, edge.b):
            if all((vert - old).len() > 1e-3 for old in out):
                out.append(vert)
    return out


def point_in_face(face, point: Vec) -> bool:
    """把点投影到面平面，做 2D 多边形包含判断。"""
    verts = face_verts(face)
    if len(verts) < 3:
        return False
    normal = face.plane.normal
    axis = max(range(3), key=lambda i: abs(normal[i]))
    keep = [i for i in range(3) if i != axis]
    poly = [(v[keep[0]], v[keep[1]]) for v in verts]
    x, y = point[keep[0]], point[keep[1]]
    inside = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-9) + xi:
            inside = not inside
        j = i
    return inside


def find_floor(bsp, x: float, y: float, z_start: float) -> tuple[float, str]:
    """向下找最高的一块可站地面；跳过天空盒和触发器。"""
    origin = Vec(x, y, z_start)
    down = Vec(0, 0, -1)
    best = None
    for face in bsp.faces:
        normal = face.plane.normal
        if normal.z < 0.5:
            continue
        mat = str(face.texinfo.mat)
        if mat.lower().startswith("tools/") or "trigger" in mat.lower():
            continue
        denom = normal.dot(down)
        if abs(denom) < 1e-6:
            continue
        t = (face.plane.dist - normal.dot(origin)) / denom
        if t <= 0:
            continue
        point = origin + down * t
        if not point_in_face(face, point):
            continue
        z = origin.z - t
        if best is None or z > best[0]:
            best = (z, mat)
    if best is None:
        raise RuntimeError(f"({x},{y}) 找不到地面")
    return best


def contents_at(bsp, x: float, y: float, z: float):
    """用 BSP 的 vis_tree 判断某点内容是否为实心。"""
    node = bsp.vis_tree()
    while hasattr(node, "plane"):
        normal = node.plane.normal
        d = normal.x * x + normal.y * y + normal.z * z - node.plane.dist
        node = node.child_pos if d < 0 else node.child_neg
    return node.contents


def main() -> int:
    props = json.loads((ROOT / "reports" / "map_props_20261122.json").read_text(encoding="utf-8"))
    out = {}
    for map_name, cfg in MAPS.items():
        bsp = BSP(cfg["bsp"])
        existing = []
        for ent in props[map_name]["props"]:
            try:
                ox, oy, oz = [float(v) for v in ent["origin"].replace(",", " ").split()[:3]]
            except ValueError:
                continue
            existing.append((ox, oy, oz, ent["model"]))

        entries = []
        for item in cfg["add"]:
            floor_z, mat = find_floor(bsp, item["x"], item["y"], cfg["z_start"])
            hull_min = MODEL_HULL_MIN[item["model"]]
            z_model = floor_z - hull_min + 0.5
            # 检查模型中心上方、以及包围盒四个角是否在实心体里
            sample_z = z_model + 30
            samples = [(item["x"], item["y"])]
            # 用 hull 半宽近似四个角；只用于判断是否贴墙
            model_name = item["model"].rsplit("/", 1)[-1]
            half_x, half_y = {
                "taxi_city.mdl": (44, 120),
                "cara_82hatchback.mdl": (86, 40),
                "trashcluster01b.mdl": (35, 60),
                "trashcluster01a.mdl": (35, 60),
                "wood_pallet001a.mdl": (35, 40),
                "plasticcrate01a.mdl": (14, 18),
                "haybails_single.mdl": (35, 45),
            }.get(model_name, (30, 30))
            for sx in (-1, 1):
                for sy in (-1, 1):
                    samples.append((item["x"] + sx * half_x, item["y"] + sy * half_y))

            solid_hits = []
            for sx, sy in samples:
                cont = contents_at(bsp, sx, sy, sample_z)
                if cont == BSPContents.SOLID:
                    solid_hits.append([round(sx, 1), round(sy, 1)])

            nearest = None
            for ox, oy, oz, model in existing:
                if abs(oz - floor_z) > 120:
                    continue
                dist = math.hypot(ox - item["x"], oy - item["y"])
                if nearest is None or dist < nearest[0]:
                    nearest = (dist, model, ox, oy, oz)

            status = "OK"
            if solid_hits:
                status = "SOLID"
            elif nearest and nearest[0] < item["min_dist"]:
                status = "TOO_CLOSE"

            entries.append({
                "target": item["target"],
                "model": item["model"],
                "x": item["x"],
                "y": item["y"],
                "floor_z": round(floor_z, 2),
                "floor_mat": mat,
                "z": round(z_model, 2),
                "z_offset": round(z_model - floor_z, 2),
                "status": status,
                "solid_hits": solid_hits,
                "nearest_prop": None if nearest is None else {
                    "dist": round(nearest[0], 1),
                    "model": nearest[1],
                    "origin": [round(nearest[2], 1), round(nearest[3], 1), round(nearest[4], 1)],
                },
            })
            print(f"{map_name:15s} {item['target']:22s} {status:9s} floor={floor_z:8.1f} z={z_model:8.1f} nearest={nearest[0] if nearest else -1:6.1f}")

        # 修复 c1 现有两台动态车的贴地 z；只记录建议，不直接改
        if map_name == "skyscraper_c1":
            fixes = []
            for target, x, y in (("c1_abandoned_taxi", -1900, -1900), ("c1_abandoned_hatch", 2000, 1800)):
                floor_z, mat = find_floor(bsp, x, y, cfg["z_start"])
                model = "models/props_vehicles/taxi_city.mdl" if target.endswith("taxi") else "models/props_vehicles/cara_82hatchback.mdl"
                z_model = floor_z - MODEL_HULL_MIN[model] + 0.5
                fixes.append({"target": target, "x": x, "y": y, "floor_z": round(floor_z, 2), "z": round(z_model, 2)})
            out["c1_existing_fixes"] = fixes
            print("c1 existing fixes:", fixes)

        out[map_name] = {"vmf": str(cfg["vmf"]), "bsp": str(cfg["bsp"]), "add": entries}

    plan_path = ROOT / "reports" / "all_maps_detail_plan_20261122.json"
    plan_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {plan_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
