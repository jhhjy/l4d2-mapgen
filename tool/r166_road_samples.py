# -*- coding: utf-8 -*-
"""R166：采样 wheat_c2 出生点东北向道路断面，找路边与地面高度。

只读 BSP；用向下射线找最近的可站立面，并记录材质名，区分
`coord2map/wheat_road` 与麦田/土坡。
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from srctools import Vec
from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP_PATH = ROOT / "maps" / "campaign" / "wheat_c2.bsp"
OUT = ROOT / "reports" / "r166_wheat_road_samples.json"
SPAWN = Vec(6200.0, 6200.0, 551.0)
YAW_DEG = 45.0


def point_in_face(face, point: Vec) -> bool:
    """判断点是否落在面的水平投影多边形内。"""
    verts = []
    for edge in face.edges:
        for v in (edge.a, edge.b):
            if all((v - old).len() > 1e-3 for old in verts):
                verts.append(v)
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


def floor_at(bsp: BSP, x: float, y: float, z_start: float = 1500.0):
    """向下找最高的非工具面，返回 (z, material)。"""
    origin = Vec(x, y, z_start)
    down = Vec(0, 0, -1)
    best = None
    for face in bsp.faces:
        n = face.plane.normal
        if n.z < 0.5:
            continue
        mat = str(face.texinfo.mat).lower()
        if mat.startswith("tools/") or "trigger" in mat or "skybox" in mat or "water" in mat:
            continue
        denom = n.dot(down)
        if abs(denom) < 1e-6:
            continue
        t = (face.plane.dist - n.dot(origin)) / denom
        if t <= 0:
            continue
        p = origin + down * t
        if p.z < 0 or not point_in_face(face, p):
            continue
        if best is None or p.z > best[0]:
            best = (p.z, str(face.texinfo.mat))
    return best


def main() -> None:
    """采样并输出道路边界。"""
    bsp = BSP(str(BSP_PATH))
    rows = []
    yaw = math.radians(YAW_DEG)
    forward = Vec(math.cos(yaw), math.sin(yaw), 0)
    left = Vec(-math.sin(yaw), math.cos(yaw), 0)
    for dist in (120, 220, 320, 420, 520, 620):
        for lateral in (-360, -300, -240, -180, -120, -60, 0, 60, 120, 180, 240, 300, 360):
            x = SPAWN.x + forward.x * dist + left.x * lateral
            y = SPAWN.y + forward.y * dist + left.y * lateral
            floor = floor_at(bsp, x, y)
            rows.append({
                "distance": dist,
                "lateral": lateral,
                "x": round(x, 1),
                "y": round(y, 1),
                "floor_z": None if floor is None else round(floor[0], 2),
                "material": None if floor is None else floor[1],
            })
    OUT.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    for dist in (120, 220, 320, 420, 520, 620):
        group = [r for r in rows if r["distance"] == dist]
        print(f"d={dist}")
        for r in group:
            print(f"  lat={r['lateral']:4d} ({r['x']:.0f},{r['y']:.0f}) z={r['floor_z']} {r['material']}")


if __name__ == "__main__":
    main()
