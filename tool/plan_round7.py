# -*- coding: utf-8 -*-
"""第七批候选落点：每张图补 2 件成组生活/施工道具。

只读 BSP/VMF，输出 reports/all_maps_detail_round7_candidates_20261122.json。
筛选：贴地、四角不落 SOLID、离最近 prop 70~220、机位视线/FOV、新件之间不重叠。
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
from srctools.filesys import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
VPK_PATH = GAME / "left4dead2" / "pak01_dir.vpk"
MODEL_CACHE: dict[str, tuple[tuple[float, float, float], tuple[float, float, float]]] = {}

# 每图两件：第一件偏“家具/大件”，第二件偏“小件/容器”。
TASKS = [
    {
        "map": "skyscraper_c1",
        "bsp": ROOT / "maps/campaign/skyscraper_c1.bsp",
        "anchor": (-2300, -1980, 596),
        "camera": (-2500, -2200, 700),
        "yaw": 19,
        "model": "models/props_downtown/booth01.mdl",
        "target": "c1_detail_newsstand",
        "range": 220,
    },
    {
        "map": "skyscraper_c1",
        "bsp": ROOT / "maps/campaign/skyscraper_c1.bsp",
        "anchor": (-2200, -2050, 596),
        "camera": (-2500, -2200, 700),
        "yaw": 19,
        "model": "models/props_junk/wood_crate002a.mdl",
        "target": "c1_detail_crate",
        "range": 200,
    },
    {
        "map": "skyscraper_c2",
        "bsp": ROOT / "maps/campaign/skyscraper_c2.bsp",
        "anchor": (1550, 2450, 376),
        "camera": (2000, 1250, 540),
        "yaw": 110,
        "model": "models/props_fairgrounds/traffic_barrel.mdl",
        "target": "c2_detail_barrel",
        "range": 220,
    },
    {
        "map": "skyscraper_c2",
        "bsp": ROOT / "maps/campaign/skyscraper_c2.bsp",
        "anchor": (1450, 2350, 376),
        "camera": (2000, 1250, 540),
        "yaw": 110,
        "model": "models/props_urban/oil_drum001.mdl",
        "target": "c2_detail_drum",
        "range": 200,
    },
    {
        "map": "skyscraper_c3",
        "bsp": ROOT / "maps/campaign/skyscraper_c3.bsp",
        "anchor": (1650, 1950, 380),
        "camera": (2000, 1250, 540),
        "yaw": 123,
        "model": "models/props_junk/wood_crate002a.mdl",
        "target": "c3_detail_crate",
        "range": 220,
    },
    {
        "map": "skyscraper_c3",
        "bsp": ROOT / "maps/campaign/skyscraper_c3.bsp",
        "anchor": (1600, 1850, 380),
        "camera": (2000, 1250, 540),
        "yaw": 123,
        "model": "models/props_fairgrounds/traffic_barrel.mdl",
        "target": "c3_detail_barrel",
        "range": 200,
    },
    {
        "map": "metro_c1",
        "bsp": ROOT / "maps/campaign/metro_c1.bsp",
        "anchor": (-1100, -1250, -760),
        "camera": (-950, -1120, -660),
        "yaw": 205,
        "model": "models/props_urban/oil_drum001.mdl",
        "target": "m1_detail_drum",
        "range": 220,
    },
    {
        "map": "metro_c1",
        "bsp": ROOT / "maps/campaign/metro_c1.bsp",
        "anchor": (-1050, -1200, -760),
        "camera": (-950, -1120, -660),
        "yaw": 205,
        "model": "models/props_junk/wood_crate002a.mdl",
        "target": "m1_detail_crate2",
        "range": 200,
    },
    {
        "map": "metro_c2",
        "bsp": ROOT / "maps/campaign/metro_c2.bsp",
        "anchor": (-2700, 450, -664),
        "camera": (-2950, 450, -610),
        "yaw": 0,
        "model": "models/props_fairgrounds/traffic_barrel.mdl",
        "target": "m2_detail_barrel",
        "range": 220,
    },
    {
        "map": "metro_c2",
        "bsp": ROOT / "maps/campaign/metro_c2.bsp",
        "anchor": (-2650, 380, -664),
        "camera": (-2950, 450, -610),
        "yaw": 0,
        "model": "models/props_urban/garbage_can002.mdl",
        "target": "m2_detail_can",
        "range": 200,
    },
    {
        "map": "metro_c3",
        "bsp": ROOT / "maps/campaign/metro_c3.bsp",
        "anchor": (-2650, 300, -664),
        "camera": (-3100, 330, -610),
        "yaw": 5,
        "model": "models/props_urban/oil_drum001.mdl",
        "target": "m3_detail_drum",
        "range": 220,
    },
    {
        "map": "metro_c3",
        "bsp": ROOT / "maps/campaign/metro_c3.bsp",
        "anchor": (-2700, 400, -664),
        "camera": (-3100, 330, -610),
        "yaw": 5,
        "model": "models/props_crates/static_crate_40.mdl",
        "target": "m3_detail_staticcrate",
        "range": 200,
    },
    {
        "map": "maze_alone",
        "bsp": ROOT / "maps/maze_alone.bsp",
        "anchor": (1950, 2250, 0),
        "camera": (1552, 2250, 80),
        "yaw": -16,
        "model": "models/props_fairgrounds/garbage_pile01.mdl",
        "target": "maze_detail_pile",
        "range": 220,
    },
    {
        "map": "maze_alone",
        "bsp": ROOT / "maps/maze_alone.bsp",
        "anchor": (2050, 2150, 0),
        "camera": (1552, 2250, 80),
        "yaw": -16,
        "model": "models/props_junk/wood_crate002a.mdl",
        "target": "maze_detail_crate2",
        "range": 200,
    },
    {
        "map": "island_c1",
        "bsp": ROOT / "maps/campaign/island_c1.bsp",
        "anchor": (1800, 400, 687),
        "camera": (1500, 50, 800),
        "yaw": 37,
        "model": "models/props_urban/oil_drum001.mdl",
        "target": "i1_detail_drum",
        "range": 220,
    },
    {
        "map": "island_c1",
        "bsp": ROOT / "maps/campaign/island_c1.bsp",
        "anchor": (1700, 450, 687),
        "camera": (1500, 50, 800),
        "yaw": 37,
        "model": "models/props_junk/wood_crate002a.mdl",
        "target": "i1_detail_crate2",
        "range": 200,
    },
    {
        "map": "island_c2",
        "bsp": ROOT / "maps/campaign/island_c2.bsp",
        "anchor": (-1900, -1950, 1228),
        "camera": (-1600, -1700, 1360),
        "yaw": 245,
        "model": "models/props_junk/barrel_fire.mdl",
        "target": "i2_detail_fire",
        "range": 220,
    },
    {
        "map": "island_c2",
        "bsp": ROOT / "maps/campaign/island_c2.bsp",
        "anchor": (-1850, -2000, 1228),
        "camera": (-1600, -1700, 1360),
        "yaw": 245,
        "model": "models/props_urban/oil_drum001.mdl",
        "target": "i2_detail_drum",
        "range": 200,
    },
    {
        "map": "island_c3",
        "bsp": ROOT / "maps/campaign/island_c3.bsp",
        "anchor": (2100, 1900, 865),
        "camera": (2050, 1500, 1000),
        "yaw": 106,
        "model": "models/props_junk/barrel_fire.mdl",
        "target": "i3_detail_fire",
        "range": 220,
    },
    {
        "map": "island_c3",
        "bsp": ROOT / "maps/campaign/island_c3.bsp",
        "anchor": (2150, 1850, 865),
        "camera": (2050, 1500, 1000),
        "yaw": 106,
        "model": "models/props_urban/garbage_can002.mdl",
        "target": "i3_detail_can",
        "range": 200,
    },
    {
        "map": "wheat_c1",
        "bsp": ROOT / "maps/campaign/wheat_c1.bsp",
        "anchor": (2700, 1350, 527),
        "camera": (2740, 1045, 540),
        "yaw": 69,
        "model": "models/props_fairgrounds/traffic_barrel.mdl",
        "target": "wheat_detail_barrel",
        "range": 220,
    },
    {
        "map": "wheat_c1",
        "bsp": ROOT / "maps/campaign/wheat_c1.bsp",
        "anchor": (2780, 1450, 527),
        "camera": (2740, 1045, 540),
        "yaw": 69,
        "model": "models/props_junk/wood_crate002a.mdl",
        "target": "wheat_detail_crate",
        "range": 200,
    },
]

BLOCK_RE = re.compile(r"\{[^{}]*\}", re.S)


def get(block: str, key: str) -> str:
    m = re.search(rf'"{re.escape(key)}"\s+"([^"]*)"', block)
    return m.group(1) if m else ""


def model_hull(model: str):
    """从 VPK 的 MDL 头读 hull_min/hull_max；源码在 104/116 偏移。"""
    if model not in MODEL_CACHE:
        fs = VPK(str(VPK_PATH))
        data = fs[model].read()
        if len(data) < 128 or data[:4] != b"IDST":
            raise RuntimeError(f"不是 MDL: {model}")
        hmin = struct.unpack_from("<3f", data, 104)
        hmax = struct.unpack_from("<3f", data, 116)
        MODEL_CACHE[model] = (hmin, hmax)
    return MODEL_CACHE[model]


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


def find_floor(bsp, x: float, y: float, z_start: float, ref_z: float):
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
    node = bsp.vis_tree()
    while hasattr(node, "plane"):
        normal = node.plane.normal
        d = normal.x * x + normal.y * y + normal.z * z - node.plane.dist
        node = node.child_pos if d < 0 else node.child_neg
    return node.contents


def solid_at(bsp, x: float, y: float, z: float) -> bool:
    return contents_at(bsp, x, y, z) == BSPContents.SOLID


def existing_props(bsp_path: Path):
    data = bsp_path.read_bytes()
    off, length, _ver, _four = struct.unpack_from("<iii4s", data, 12)
    text = data[off:off + length].decode("latin-1", "replace")
    out = []
    for m in BLOCK_RE.finditer(text):
        block = m.group(0)
        cls = get(block, "classname")
        if not cls.startswith("prop_"):
            continue
        try:
            x, y, z = [float(v) for v in get(block, "origin").split()[:3]]
        except ValueError:
            continue
        out.append((x, y, z, get(block, "model"), cls))
    return out


def line_of_sight(bsp, camera, target) -> bool:
    for i in range(1, 12):
        t = i / 12.0
        if solid_at(
            bsp,
            camera[0] + (target[0] - camera[0]) * t,
            camera[1] + (target[1] - camera[1]) * t,
            camera[2] + (target[2] - camera[2]) * t,
        ):
            return False
    return True


def fov_ok(camera, yaw: float, target) -> bool:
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
    per_map_placed: dict[str, list[tuple[float, float, str]]] = {}
    for cfg in TASKS:
        key = f"{cfg['map']}:{cfg['target']}"
        bsp = BSP(cfg["bsp"])
        props = existing_props(cfg["bsp"])
        hmin, hmax = model_hull(cfg["model"])
        half_x = max(abs(hmin[0]), abs(hmax[0])) + 4
        half_y = max(abs(hmin[1]), abs(hmax[1])) + 4
        ref = cfg["anchor"]
        rng = cfg["range"]
        step = 20
        candidates = []
        placed = per_map_placed.setdefault(cfg["map"], [])
        for ix in range(-rng, rng + 1, step):
            for iy in range(-rng, rng + 1, step):
                x = ref[0] + ix
                y = ref[1] + iy
                floor = find_floor(bsp, x, y, ref[2] + 900, ref[2])
                if floor is None:
                    continue
                floor_z, mat = floor
                z_model = floor_z - hmin[2] + 0.5
                samples = [(x, y)]
                for sx in (-1, 1):
                    for sy in (-1, 1):
                        samples.append((x + sx * half_x, y + sy * half_y))
                if any(solid_at(bsp, sx, sy, z_model + 30) for sx, sy in samples):
                    continue
                # 新件互不重叠
                if any(math.hypot(x - px, y - py) < 70 for px, py, _t in placed):
                    continue
                nearest = None
                for px, py, pz, pm, _pc in props:
                    if abs(pz - floor_z) > 160:
                        continue
                    dist = math.hypot(px - x, py - y)
                    if nearest is None or dist < nearest[0]:
                        nearest = (dist, pm)
                if nearest and not (70 <= nearest[0] <= 220):
                    continue
                target = (x, y, z_model + 40)
                if not line_of_sight(bsp, cfg["camera"], target):
                    continue
                if not fov_ok(cfg["camera"], cfg["yaw"], target):
                    continue
                cam_dist = math.sqrt(sum((target[i] - cfg["camera"][i]) ** 2 for i in range(3)))
                if not (120 <= cam_dist <= 1100):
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
                    "half": [round(half_x, 1), round(half_y, 1)],
                    "score": round(abs((nearest[0] if nearest else 120) - 100) * 2 + cam_dist * 0.08, 2),
                })
        candidates.sort(key=lambda c: c["score"])
        # 选第一个最优，登记供同图下一件避让
        if candidates:
            best = candidates[0]
            placed.append((best["x"], best["y"], cfg["target"]))
        out[key] = {
            "map": cfg["map"],
            "bsp": str(cfg["bsp"]),
            "target": cfg["target"],
            "model": cfg["model"],
            "camera": list(cfg["camera"]),
            "yaw": cfg["yaw"],
            "anchor": list(ref),
            "hull_min": list(hmin),
            "hull_max": list(hmax),
            "top": candidates[:8],
        }
        print(f"--- {key}: {len(candidates)} candidates")
        for c in candidates[:5]:
            print(
                f"  ({c['x']:.0f},{c['y']:.0f}) z={c['z']:.1f} mat={c['floor_mat']} "
                f"cam={c['cam_dist']:.0f} nearest={c['nearest_dist']} {c['nearest_model']}"
            )

    plan_path = ROOT / "reports" / "all_maps_detail_round7_candidates_20261122.json"
    plan_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {plan_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
