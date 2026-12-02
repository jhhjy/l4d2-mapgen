# -*- coding: utf-8 -*-
"""第五批候选落点搜索：地铁 c1/c2/c3、海岛 c1/c2/c3。

只读 BSP/VMF，输出 reports/all_maps_detail_plan_round5_20261122.json。
筛选条件：贴地、四角不落 SOLID、离现有道具足够远、在现有实拍机位视线内。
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

MODEL_HULL_MIN = {
    "models/props_junk/trashcluster01b.mdl": -7.11635,
    "models/props_junk/wood_pallet001a.mdl": -6.17955,
    "models/props_junk/plasticcrate01a.mdl": -11.731449,
}
MODEL_HALF = {
    "models/props_junk/trashcluster01b.mdl": (35, 60),
    "models/props_junk/wood_pallet001a.mdl": (35, 40),
    "models/props_junk/plasticcrate01a.mdl": (14, 18),
}

# 每张图的锚点（现有细节道具）、机位、搜索范围和模型。
MAPS = {
    "metro_c1": {
        "bsp": ROOT / "maps" / "campaign" / "metro_c1.bsp",
        "vmf": ROOT / "maps" / "campaign" / "metro_c1.vmf",
        "anchor": (-1050, -1250, -760.38),
        "camera": (-1346, -1310, -680),
        "yaw": 12,
        "model": "models/props_junk/plasticcrate01a.mdl",
        "target": "m1_detail_crate",
        "min_dist": 110,
        "range": 260,
    },
    "metro_c2": {
        "bsp": ROOT / "maps" / "campaign" / "metro_c2.bsp",
        "vmf": ROOT / "maps" / "campaign" / "metro_c2.vmf",
        "anchor": (-2750, 400, -659.77),
        "camera": (-3100, 330, -610),
        "yaw": 5,
        "model": "models/props_junk/trashcluster01b.mdl",
        "target": "m2_detail_trash",
        "min_dist": 150,
        "range": 300,
    },
    "metro_c3": {
        "bsp": ROOT / "maps" / "campaign" / "metro_c3.bsp",
        "vmf": ROOT / "maps" / "campaign" / "metro_c3.vmf",
        "anchor": (-2750, 380, -659.77),
        "camera": (-3100, 330, -610),
        "yaw": 5,
        "model": "models/props_junk/trashcluster01b.mdl",
        "target": "m3_detail_trash",
        "min_dist": 150,
        "range": 300,
    },
    "island_c1": {
        "bsp": ROOT / "maps" / "campaign" / "island_c1.bsp",
        "vmf": ROOT / "maps" / "campaign" / "island_c1.vmf",
        "anchor": (1850, 250, 689.78),
        "camera": (1500, 50, 800),
        "yaw": 30,
        "model": "models/props_junk/wood_pallet001a.mdl",
        "target": "i1_detail_pallet",
        "min_dist": 120,
        "range": 300,
    },
    "island_c2": {
        "bsp": ROOT / "maps" / "campaign" / "island_c2.bsp",
        "vmf": ROOT / "maps" / "campaign" / "island_c2.vmf",
        "anchor": (-1950, -2050, 1228.51),
        "camera": (-1600, -1700, 1360),
        "yaw": 225,
        "model": "models/props_junk/plasticcrate01a.mdl",
        "target": "i2_detail_crate",
        "min_dist": 130,
        "range": 280,
    },
    "island_c3": {
        "bsp": ROOT / "maps" / "campaign" / "island_c3.bsp",
        "vmf": ROOT / "maps" / "campaign" / "island_c3.vmf",
        "anchor": (2050, 1800, 869.54),
        "camera": (1850, 1600, 1000),
        "yaw": 60,
        "model": "models/props_junk/plasticcrate01a.mdl",
        "target": "i3_detail_crate",
        "min_dist": 130,
        "range": 260,
    },
}

BLOCK_RE = re.compile(r"\{[^{}]*\}", re.S)


def get(block: str, key: str) -> str:
    match = re.search(rf'"{key}"\s+"([^"]*)"', block)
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
    return contents_at(bsp, x, y, z) == BSPContents.SOLID


def existing_props(bsp_path: Path) -> list[tuple[float, float, float, str]]:
    """从 BSP ENTITIES 提取所有 prop_* 的坐标，用于距离判断。"""
    data = bsp_path.read_bytes()
    off, length, _ver, _four = struct.unpack_from("<iii4s", data, 12)
    text = data[off:off + length].decode("latin-1", "replace")
    out = []
    for match in BLOCK_RE.finditer(text):
        block = match.group(0)
        cls = get(block, "classname")
        if not cls.startswith("prop_"):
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
    """检查目标是否在相机水平视野约 35 度、垂直约 30 度内。"""
    dx = target[0] - camera[0]
    dy = target[1] - camera[1]
    horiz = math.hypot(dx, dy)
    if horiz < 1e-3:
        return False
    dot = (dx * math.cos(math.radians(yaw)) + dy * math.sin(math.radians(yaw))) / horiz
    angle = math.degrees(math.acos(max(-1.0, min(1.0, dot))))
    if angle > 35:
        return False
    vertical = abs(math.degrees(math.atan2(target[2] - camera[2], horiz)))
    return vertical < 30


def main() -> int:
    out = {}
    for name, cfg in MAPS.items():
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
                solid_hits = [s for s in samples if solid_at(bsp, s[0], s[1], z_model + 30)]
                if solid_hits:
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
                if not (200 <= cam_dist <= 1600):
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
                    "score": round((nearest[0] if nearest else 200) + min(cam_dist, 900) * 0.2, 2),
                })
        candidates.sort(key=lambda c: c["score"], reverse=True)
        out[name] = {
            "vmf": str(cfg["vmf"]),
            "bsp": str(cfg["bsp"]),
            "target": cfg["target"],
            "model": cfg["model"],
            "camera": list(cfg["camera"]),
            "yaw": cfg["yaw"],
            "top": candidates[:8],
        }
        print(f"--- {name}: {len(candidates)} candidates")
        for c in candidates[:5]:
            print(
                f"  ({c['x']:.0f},{c['y']:.0f}) z={c['z']:.1f} mat={c['floor_mat']} "
                f"cam={c['cam_dist']:.0f} nearest={c['nearest_dist']} {c['nearest_model']}"
            )

    plan_path = ROOT / "reports" / "all_maps_detail_round5_candidates_20261122.json"
    plan_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {plan_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
