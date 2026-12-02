# -*- coding: utf-8 -*-
"""第六批候选落点搜索：只补低密度地图（高楼 c1/c2/c3、海岛 c1/c2/c3、农场）。

只读 BSP/VMF，输出 reports/all_maps_detail_round6_candidates_20261122.json。
筛选条件：贴地、四角不落 SOLID、离最近 prop 足够远、在指定机位视线和 FOV 内。
"""
from __future__ import annotations

import json
import math
import re
import struct
from pathlib import Path

from srctools import Vec
from srctools.bsp import BSP
from srctools.const import BSPContents

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")

# 模型包围盒最低点与平面半宽（沿用已实拍验证过的常量）。
MODEL_HULL_MIN = {
    "models/props_junk/trashcluster01b.mdl": -7.11635,
    "models/props_junk/trashcluster01a.mdl": -7.11635,
    "models/props_junk/wood_pallet001a.mdl": -6.17955,
    "models/props_junk/plasticcrate01a.mdl": -11.731449,
    "models/props_junk/dumpster_2.mdl": -0.250001,
    "models/props_unique/haybails_single.mdl": -2.574691,
    "models/props_urban/tire001.mdl": -17.035275,
}
MODEL_HALF = {
    "models/props_junk/trashcluster01b.mdl": (35, 60),
    "models/props_junk/trashcluster01a.mdl": (35, 60),
    "models/props_junk/wood_pallet001a.mdl": (35, 40),
    "models/props_junk/plasticcrate01a.mdl": (14, 18),
    "models/props_junk/dumpster_2.mdl": (26, 40),
    "models/props_unique/haybails_single.mdl": (35, 45),
    "models/props_urban/tire001.mdl": (6, 17),
}

# 每个候选点：锚点、机位、模型、最小道具距离、搜索半径。
TASKS = [
    {
        "map": "skyscraper_c1",
        "bsp": ROOT / "maps" / "campaign" / "skyscraper_c1.bsp",
        "vmf": ROOT / "maps" / "campaign" / "skyscraper_c1.vmf",
        "anchor": (-2150, -2150, 602.62),
        "camera": (-2500, -2200, 700),
        "yaw": 58,
        "model": "models/props_junk/wood_pallet001a.mdl",
        "target": "c1_detail_pallet",
        "min_dist": 130,
        "range": 230,
    },
    {
        "map": "skyscraper_c2",
        "bsp": ROOT / "maps" / "campaign" / "skyscraper_c2.bsp",
        "vmf": ROOT / "maps" / "campaign" / "skyscraper_c2.vmf",
        "anchor": (1750, 2050, 376.75),
        "camera": (2000, 1250, 540),
        "yaw": 124,
        "model": "models/props_junk/wood_pallet001a.mdl",
        "target": "c2_detail_pallet",
        "min_dist": 130,
        "range": 260,
    },
    {
        "map": "skyscraper_c3",
        "bsp": ROOT / "maps" / "campaign" / "skyscraper_c3.bsp",
        "vmf": ROOT / "maps" / "campaign" / "skyscraper_c3.vmf",
        "anchor": (1650, 2050, 380.75),
        "camera": (2000, 1250, 540),
        "yaw": 124,
        "model": "models/props_urban/tire001.mdl",
        "target": "c3_detail_tire",
        "min_dist": 130,
        "range": 260,
    },
    {
        "map": "island_c1",
        "bsp": ROOT / "maps" / "campaign" / "island_c1.bsp",
        "vmf": ROOT / "maps" / "campaign" / "island_c1.vmf",
        "anchor": (1800, 275, 688.0),
        "camera": (1500, 50, 800),
        "yaw": 37,
        "model": "models/props_urban/tire001.mdl",
        "target": "i1_detail_tire",
        "min_dist": 130,
        "range": 260,
    },
    {
        "map": "island_c2",
        "bsp": ROOT / "maps" / "campaign" / "island_c2.bsp",
        "vmf": ROOT / "maps" / "campaign" / "island_c2.vmf",
        "anchor": (-1900, -2075, 1230.0),
        "camera": (-1600, -1700, 1360),
        "yaw": 231,
        "model": "models/props_junk/trashcluster01b.mdl",
        "target": "i2_detail_trash",
        "min_dist": 130,
        "range": 260,
    },
    {
        "map": "island_c3",
        "bsp": ROOT / "maps" / "campaign" / "island_c3.bsp",
        "vmf": ROOT / "maps" / "campaign" / "island_c3.vmf",
        "anchor": (2050, 1800, 869.54),
        "camera": (2050, 1500, 1000),
        "yaw": 90,
        "model": "models/props_junk/wood_pallet001a.mdl",
        "target": "i3_detail_pallet",
        "min_dist": 130,
        "range": 260,
    },
    {
        "map": "wheat_c1",
        "bsp": ROOT / "maps" / "campaign" / "wheat_c1.bsp",
        "vmf": ROOT / "maps" / "campaign" / "wheat_c1.vmf",
        "anchor": (2800, 1200, 527.68),
        "camera": (2740, 1045, 540),
        "yaw": 69,
        "model": "models/props_urban/tire001.mdl",
        "target": "wheat_detail_tire",
        "min_dist": 130,
        "range": 260,
    },
    {
        "map": "wheat_c1",
        "bsp": ROOT / "maps" / "campaign" / "wheat_c1.bsp",
        "vmf": ROOT / "maps" / "campaign" / "wheat_c1.vmf",
        "anchor": (1700, 2900, 522.07),
        "camera": (2000, 2600, 620),
        "yaw": 135,
        "model": "models/props_unique/haybails_single.mdl",
        "target": "wheat_detail_hay2",
        "min_dist": 140,
        "range": 260,
    },
]

BLOCK_RE = re.compile(r"\{[^{}]*\}", re.S)


def get(block: str, key: str) -> str:
    """从实体块里取一个 keyvalue。"""
    match = re.search(rf'"{re.escape(key)}"\s+"([^"]*)"', block)
    return match.group(1) if match else ""


def face_verts(face):
    """取面的顶点（边端点去重）。"""
    out = []
    for edge in face.edges:
        for vert in (edge.a, edge.b):
            if all((vert - old).len() > 1e-3 for old in out):
                out.append(vert)
    return out


def point_in_face(face, point: Vec) -> bool:
    """2D 多边形包含判断，用于判断射线落点是否在面内。"""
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


def find_floor(bsp, x: float, y: float, z_start: float, ref_z: float) -> tuple[float, str] | None:
    """向下找最高可站地面，跳过触发器与天空盒；只接受参考高度附近的地面。"""
    origin = Vec(x, y, z_start)
    down = Vec(0, 0, -1)
    best = None
    for face in bsp.faces:
        normal = face.plane.normal
        if normal.z < 0.5:
            continue
        mat = str(face.texinfo.mat)
        if mat.lower().startswith("tools/") or "trigger" in mat.lower() or "skybox" in mat.lower():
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
        if abs(z - ref_z) > 160:
            continue
        if best is None or z > best[0]:
            best = (z, mat)
    return best


def contents_at(bsp, x: float, y: float, z: float):
    """用 vis_tree 判断某点内容。"""
    node = bsp.vis_tree()
    while hasattr(node, "plane"):
        normal = node.plane.normal
        d = normal.x * x + normal.y * y + normal.z * z - node.plane.dist
        node = node.child_pos if d < 0 else node.child_neg
    return node.contents


def solid_at(bsp, x: float, y: float, z: float) -> bool:
    """判断点是否落在 SOLID 体。"""
    return contents_at(bsp, x, y, z) == BSPContents.SOLID


def existing_props(bsp_path: Path) -> list[tuple[float, float, float, str]]:
    """从 BSP ENTITIES 提取所有 prop_* 的坐标，用于距离判断。"""
    data = bsp_path.read_bytes()
    off, length, _ver, _four = struct.unpack_from("<iii4s", data, 12)
    text = data[off:off + length].decode("latin-1", "replace")
    out = []
    for match in BLOCK_RE.finditer(text):
        block = match.group(0)
        if not get(block, "classname").startswith("prop_"):
            continue
        try:
            x, y, z = [float(v) for v in get(block, "origin").split()[:3]]
        except ValueError:
            continue
        out.append((x, y, z, get(block, "model")))
    return out


def line_of_sight(bsp, camera: tuple[float, float, float], target: tuple[float, float, float]) -> bool:
    """相机到目标中心采样，遇到 SOLID 则视为被挡。"""
    for i in range(1, 11):
        t = i / 11.0
        x = camera[0] + (target[0] - camera[0]) * t
        y = camera[1] + (target[1] - camera[1]) * t
        z = camera[2] + (target[2] - camera[2]) * t
        if solid_at(bsp, x, y, z):
            return False
    return True


def fov_ok(camera, yaw: float, target) -> bool:
    """检查目标是否在相机水平视野约 40 度、垂直约 32 度内。"""
    dx = target[0] - camera[0]
    dy = target[1] - camera[1]
    horiz = math.hypot(dx, dy)
    if horiz < 1e-3:
        return False
    dot = (dx * math.cos(math.radians(yaw)) + dy * math.sin(math.radians(yaw))) / horiz
    angle = math.degrees(math.acos(max(-1.0, min(1.0, dot))))
    if angle > 40:
        return False
    vertical = abs(math.degrees(math.atan2(target[2] - camera[2], horiz)))
    return vertical < 32


def main() -> int:
    out = {}
    for cfg in TASKS:
        key = f"{cfg['map']}:{cfg['target']}"
        bsp = BSP(cfg["bsp"])
        props = existing_props(cfg["bsp"])
        ref = cfg["anchor"]
        step = 25
        rng = cfg["range"]
        candidates = []
        for ix in range(-rng, rng + 1, step):
            for iy in range(-rng, rng + 1, step):
                x = ref[0] + ix
                y = ref[1] + iy
                floor = find_floor(bsp, x, y, ref[2] + 900, ref[2])
                if floor is None:
                    continue
                floor_z, mat = floor
                model = cfg["model"]
                z_model = floor_z - MODEL_HULL_MIN[model] + 0.5
                half_x, half_y = MODEL_HALF[model]
                samples = [(x, y)]
                for sx in (-1, 1):
                    for sy in (-1, 1):
                        samples.append((x + sx * half_x, y + sy * half_y))
                if any(solid_at(bsp, sx, sy, z_model + 30) for sx, sy in samples):
                    continue
                nearest = None
                for px, py, pz, pm in props:
                    if abs(pz - floor_z) > 160:
                        continue
                    dist = math.hypot(px - x, py - y)
                    if nearest is None or dist < nearest[0]:
                        nearest = (dist, pm)
                if nearest and nearest[0] < cfg["min_dist"]:
                    continue
                target = (x, y, z_model + 40)
                if not line_of_sight(bsp, cfg["camera"], target):
                    continue
                if not fov_ok(cfg["camera"], cfg["yaw"], target):
                    continue
                cam_dist = math.sqrt(sum((target[i] - cfg["camera"][i]) ** 2 for i in range(3)))
                if not (120 <= cam_dist <= 1200):
                    continue
                candidates.append({
                    "x": round(x, 2),
                    "y": round(y, 2),
                    "floor_z": round(floor_z, 2),
                    "z": round(z_model, 2),
                    "floor_mat": mat,
                    "cam_dist": round(cam_dist, 1),
                    "nearest_dist": None if nearest is None else round(nearest[0], 1),
                    "nearest_model": None if nearest is None else nearest[1],
                    "score": round(abs((nearest[0] if nearest else 240) - 160) * 2 + cam_dist * 0.1, 2),
                })
        candidates.sort(key=lambda c: c["score"])
        out[key] = {
            "map": cfg["map"],
            "vmf": str(cfg["vmf"]),
            "bsp": str(cfg["bsp"]),
            "target": cfg["target"],
            "model": cfg["model"],
            "camera": list(cfg["camera"]),
            "yaw": cfg["yaw"],
            "anchor": list(ref),
            "top": candidates[:10],
        }
        print(f"--- {key}: {len(candidates)} candidates")
        for c in candidates[:6]:
            print(
                f"  ({c['x']:.0f},{c['y']:.0f}) z={c['z']:.1f} mat={c['floor_mat']} "
                f"cam={c['cam_dist']:.0f} nearest={c['nearest_dist']} {c['nearest_model']}"
            )

    plan_path = ROOT / "reports" / "all_maps_detail_round6_candidates_20261122.json"
    plan_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {plan_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
