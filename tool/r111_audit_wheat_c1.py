#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R111 wheat_c1 只读审计：统计地形材质、水平面面积、位移面和低处候选。
不修改 VMF/BSP，只输出 JSON 与终端摘要。
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "wheat_c1.vmf"
OUT = ROOT / "reports" / "r111_wheat_c1_audit.json"

TOKEN_RE = re.compile(r'"([^"]*)"|([{}])|([^\s{}"]+)')
PLANE_RE = re.compile(r'\(\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*\)')


def parse_vmf(text: str):
    """把 VMF 的 KeyValues 转成节点树；节点保存 props 与子节点。"""
    tokens = []
    for m in TOKEN_RE.finditer(text):
        if m.group(2) is not None:
            tokens.append(("brace", m.group(2)))
        elif m.group(1) is not None:
            tokens.append(("str", m.group(1)))
        elif m.group(3) is not None:
            # VMF 根块名（versioninfo/world/entity/solid/side）通常不加引号。
            tokens.append(("bare", m.group(3)))
    pos = 0

    def parse_block(stop_at_brace=False):
        nonlocal pos
        node = {"props": defaultdict(list), "children": []}
        while pos < len(tokens):
            typ, val = tokens[pos]
            if typ == "brace" and val == "}":
                pos += 1
                if stop_at_brace:
                    return node
                continue
            if typ == "brace" and val == "{":
                pos += 1
                child = parse_block(True)
                node["children"].append(child)
                continue
            if typ not in {"str", "bare"}:
                pos += 1
                continue
            key = val
            pos += 1
            if pos >= len(tokens):
                break
            typ2, val2 = tokens[pos]
            if typ2 == "brace" and val2 == "{":
                pos += 1
                child = parse_block(True)
                child["name"] = key
                node["children"].append(child)
                continue
            if typ2 in {"str", "bare"}:
                node["props"][key].append(val2)
                pos += 1
                continue
            pos += 1
        return node

    return parse_block(False)


def get_prop(node, key, default=""):
    vals = node.get("props", {}).get(key)
    return vals[-1] if vals else default


def nodes_by_name(node, name):
    if node.get("name") == name:
        yield node
    for c in node.get("children", []):
        yield from nodes_by_name(c, name)


def points_from_plane(plane: str):
    return [tuple(float(v) for v in m) for m in PLANE_RE.findall(plane)]


def face_geometry(pts):
    """返回三角面面积、法线 Z 分量、是否水平。"""
    if len(pts) != 3:
        return 0.0, 0.0, False
    ax, ay, az = pts[1][0] - pts[0][0], pts[1][1] - pts[0][1], pts[1][2] - pts[0][2]
    bx, by, bz = pts[2][0] - pts[0][0], pts[2][1] - pts[0][1], pts[2][2] - pts[0][2]
    nx = ay * bz - az * by
    ny = az * bx - ax * bz
    nz = ax * by - ay * bx
    length = math.sqrt(nx * nx + ny * ny + nz * nz)
    if length <= 1e-9:
        return 0.0, 0.0, False
    area = 0.5 * length
    nz_norm = nz / length
    return area, nz_norm, abs(nz_norm) > 0.7


def bbox(pts):
    return [round(min(p[0] for p in pts), 1), round(min(p[1] for p in pts), 1),
            round(min(p[2] for p in pts), 1), round(max(p[0] for p in pts), 1),
            round(max(p[1] for p in pts), 1), round(max(p[2] for p in pts), 1)]


def main():
    text = VMF.read_text(encoding="utf-8", errors="replace")
    root = parse_vmf(text)
    world = next(iter(nodes_by_name(root, "world")), {"children": []})
    entities = list(nodes_by_name(root, "entity"))
    entity_classes = Counter(get_prop(e, "classname") for e in entities)

    mat_faces = Counter()
    mat_area = defaultdict(float)
    mat_up_area = defaultdict(float)
    mat_down_area = defaultdict(float)
    mat_disp_faces = Counter()
    mat_z_values = defaultdict(list)
    up_faces = []
    disp_faces = 0

    owners = [("world", world)] + [(f"entity:{get_prop(e,'classname')}", e) for e in entities]
    for owner, node in owners:
        for solid in nodes_by_name(node, "solid"):
            sides = list(nodes_by_name(solid, "side"))
            if not sides:
                continue
            for side in sides:
                mat = get_prop(side, "material", "<none>")
                pts = points_from_plane(get_prop(side, "plane"))
                area, nz, horizontal = face_geometry(pts)
                has_disp = any(c.get("name") == "dispinfo" for c in side.get("children", []))
                mat_faces[mat] += 1
                mat_area[mat] += area
                if horizontal:
                    if nz > 0:
                        mat_up_area[mat] += area
                    else:
                        mat_down_area[mat] += area
                    mat_z_values[mat].append(round(sum(p[2] for p in pts) / 3.0, 1))
                if has_disp:
                    disp_faces += 1
                    mat_disp_faces[mat] += 1
                if horizontal and nz > 0 and area > 20000:
                    up_faces.append({
                        "owner": owner,
                        "material": mat,
                        "area": round(area, 1),
                        "z": round(sum(p[2] for p in pts) / 3.0, 1),
                        "bbox": bbox(pts),
                        "displacement": has_disp,
                    })

    # 只保留与地形/低洼相关的材质，方便定位。
    terrain_keys = ("wheat", "soil", "grass", "rut", "road", "stubble", "mud", "dirt", "ground")
    terrain = {}
    for mat in sorted(set(mat_faces) | set(mat_up_area)):
        low = mat.lower()
        if not any(k in low for k in terrain_keys):
            continue
        zs = mat_z_values.get(mat, [])
        terrain[mat] = {
            "faces": mat_faces.get(mat, 0),
            "tri_area_all": round(mat_area.get(mat, 0.0), 1),
            "up_area": round(mat_up_area.get(mat, 0.0), 1),
            "down_area": round(mat_down_area.get(mat, 0.0), 1),
            "disp_faces": mat_disp_faces.get(mat, 0),
            "up_face_z_min": min(zs) if zs else None,
            "up_face_z_max": max(zs) if zs else None,
        }

    # 低处水平面候选：按 Z 从低到高，找面积较大的上表面。
    up_faces.sort(key=lambda f: (f["z"], -f["area"]))
    low_faces = [f for f in up_faces if f["z"] <= 0][:60]
    largest_up = sorted(up_faces, key=lambda f: f["area"], reverse=True)[:40]

    result = {
        "map": "wheat_c1",
        "vmf": str(VMF),
        "vmf_bytes": VMF.stat().st_size,
        "vmf_sha256": hashlib.sha256(VMF.read_bytes()).hexdigest(),
        "entities": len(entities),
        "entity_classes_top": dict(entity_classes.most_common(30)),
        "solids": sum(1 for _ in nodes_by_name(root, "solid")),
        "material_faces_top": dict(mat_faces.most_common(40)),
        "terrain_materials": terrain,
        "disp_faces": disp_faces,
        "disp_materials": dict(mat_disp_faces.most_common(20)),
        "up_faces_low_sample": low_faces,
        "up_faces_largest": largest_up,
        "precipitation_entities": {
            cls: entity_classes.get(cls, 0)
            for cls in ("func_precipitation", "info_particle_system", "env_fog_controller", "logic_script")
        },
        "water_entities": {
            cls: entity_classes.get(cls, 0)
            for cls in ("func_water_analog", "func_water", "water")
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"VMF_BYTES={result['vmf_bytes']}")
    print(f"VMF_SHA256={result['vmf_sha256']}")
    print(f"ENTITIES={result['entities']} SOLIDS={result['solids']} DISP_FACES={disp_faces}")
    print("TERRAIN=" + json.dumps(terrain, ensure_ascii=False))
    print("TOP_MATERIALS=" + json.dumps(result["material_faces_top"], ensure_ascii=False))
    print("PRECIP=" + json.dumps(result["precipitation_entities"], ensure_ascii=False))
    print("LOW_FACES=" + json.dumps(low_faces[:12], ensure_ascii=False))


if __name__ == "__main__":
    main()
