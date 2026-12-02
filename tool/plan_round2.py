# -*- coding: utf-8 -*-
"""第二轮纯视觉细节落点：c2/c3 大垃圾箱、迷宫纸箱、海岛 c3 轮胎。

只读 BSP/VMF，输出 reports/all_maps_detail_plan_round2_20261122.json。
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from srctools import Vec
from srctools.bsp import BSP
from srctools.const import BSPContents

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")

MODEL_HULL_MIN = {
    "models/props_junk/dumpster_2.mdl": -0.250001,
    "models/props_junk/cardboard_box04.mdl": -14.072499,
    "models/props_urban/tire001.mdl": -17.035275,
}
HALF = {
    "models/props_junk/dumpster_2.mdl": (26, 40),
    "models/props_junk/cardboard_box04.mdl": (20, 23),
    "models/props_urban/tire001.mdl": (6, 17),
}

MAPS = {
    "skyscraper_c2": {
        "bsp": ROOT / "maps" / "campaign" / "skyscraper_c2.bsp",
        "vmf": ROOT / "maps" / "campaign" / "skyscraper_c2.vmf",
        "z_start": 4000,
        "add": [
            {"target": "c2_detail_dumpster", "model": "models/props_junk/dumpster_2.mdl", "x": 1750, "y": 1650, "min_dist": 120},
        ],
    },
    "skyscraper_c3": {
        "bsp": ROOT / "maps" / "campaign" / "skyscraper_c3.bsp",
        "vmf": ROOT / "maps" / "campaign" / "skyscraper_c3.vmf",
        "z_start": 4000,
        "add": [
            {"target": "c3_detail_dumpster", "model": "models/props_junk/dumpster_2.mdl", "x": 1650, "y": 1650, "min_dist": 180},
        ],
    },
    "maze_alone": {
        "bsp": ROOT / "maps" / "maze_alone.bsp",
        "vmf": ROOT / "maps" / "maze_alone.vmf",
        "z_start": 200,
        "add": [
            {"target": "maze_detail_box1", "model": "models/props_junk/cardboard_box04.mdl", "x": 1680, "y": 2350, "min_dist": 30},
            {"target": "maze_detail_box2", "model": "models/props_junk/cardboard_box04.mdl", "x": 1650, "y": 2150, "min_dist": 30},
        ],
    },
    "island_c3": {
        "bsp": ROOT / "maps" / "campaign" / "island_c3.bsp",
        "vmf": ROOT / "maps" / "campaign" / "island_c3.vmf",
        "z_start": 4000,
        "add": [
            {"target": "i3_detail_tire", "model": "models/props_urban/tire001.mdl", "x": 2200, "y": 2100, "min_dist": 100},
        ],
    },
}


def face_verts(face):
    out = []
    for edge in face.edges:
        for vert in (edge.a, edge.b):
            if all((vert - old).len() > 1e-3 for old in out):
                out.append(vert)
    return out


def point_in_face(face, point: Vec) -> bool:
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
            z_model = floor_z - MODEL_HULL_MIN[item["model"]] + 0.5
            half_x, half_y = HALF[item["model"]]
            samples = [(item["x"], item["y"])]
            for sx in (-1, 1):
                for sy in (-1, 1):
                    samples.append((item["x"] + sx * half_x, item["y"] + sy * half_y))
            solid_hits = []
            for sx, sy in samples:
                if contents_at(bsp, sx, sy, z_model + 30) == BSPContents.SOLID:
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
            print(f"{map_name:15s} {item['target']:20s} {status:9s} floor={floor_z:8.1f} z={z_model:8.1f} nearest={nearest[0] if nearest else -1:6.1f}")

        out[map_name] = {"vmf": str(cfg["vmf"]), "bsp": str(cfg["bsp"]), "add": entries}

    p = ROOT / "reports" / "all_maps_detail_plan_round2_20261122.json"
    p.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
