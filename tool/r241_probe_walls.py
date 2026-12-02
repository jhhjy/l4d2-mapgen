# -*- coding: utf-8 -*-
"""R241：只读探测 metro_c2 平台上方天花板与出生房间正前墙面。

用于判断可见灯具/站牌是否可以贴顶、贴墙放置。
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))

from srctools import Vec
from srctools.bsp import BSP
from r92_island_c3_groundfix import face_verts  # noqa: E402

BSP_PATH = ROOT / "maps" / "campaign" / "metro_c2.bsp"
bsp = BSP(str(BSP_PATH))


def ray_brush_hits(origin: Vec, direction: Vec, limit: int = 12):
    """沿射线找刷面交点，只用于定位墙面/天花板。"""
    hits = []
    for face in bsp.faces:
        n = face.plane.normal
        # 只取与射线相对、可能挡住的平面。
        if abs(n.dot(direction)) < 1e-4:
            continue
        # 射线与平面交点
        denom = n.dot(direction)
        if abs(denom) < 1e-6:
            continue
        t = (face.plane.dist - n.dot(origin)) / denom
        if t < 1.0:
            continue
        p = origin + direction * t
        if not face_in_bounds(face, p):
            continue
        hits.append((t, p, str(face.texinfo.mat), n))
    hits.sort(key=lambda h: h[0])
    return hits[:limit]


def face_in_bounds(face, p: Vec) -> bool:
    """用面顶点包围盒快速判断交点是否在面内（近似）。"""
    verts = face_verts(face)
    if not verts:
        return False
    mn = Vec(min(v.x for v in verts), min(v.y for v in verts), min(v.z for v in verts))
    mx = Vec(max(v.x for v in verts), max(v.y for v in verts), max(v.z for v in verts))
    eps = 4.0
    return mn.x - eps <= p.x <= mx.x + eps and mn.y - eps <= p.y <= mx.y + eps and mn.z - eps <= p.z <= mx.z + eps


print("PLATFORM CEILING / Y=330")
for x in (-3300, -3050, -2800, -2550, -2300, -2050):
    print(f"x={x}")
    for h in ray_brush_hits(Vec(x, 330, -488), Vec(0, 0, 1), 4):
        print(f"  t={h[0]:.1f} p=({h[1].x:.1f},{h[1].y:.1f},{h[1].z:.1f}) mat={h[2]} n={h[3]}")

print("SPAWN FRONT WALL / X=-3724 Y=2796 Z=-650, dir -Y")
for h in ray_brush_hits(Vec(-3724.56, 2796.69, -650), Vec(0, -1, 0), 16):
    print(f"t={h[0]:.1f} p=({h[1].x:.1f},{h[1].y:.1f},{h[1].z:.1f}) mat={h[2]} n={h[3]}")
