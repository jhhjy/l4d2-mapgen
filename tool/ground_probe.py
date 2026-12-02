# -*- coding: utf-8 -*-
"""从高空向下打射线，查指定 (x, y) 的地面高度与材质。

用法：
    python tool/ground_probe.py <bsp> <x> <y> [z_start] [--max-hits 8]

只读，不修改 BSP。用于给纯视觉道具找贴地 z，避免悬空/埋地。
"""
from __future__ import annotations

import argparse
from pathlib import Path

from srctools import Vec
from srctools.bsp import BSP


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


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("bsp")
    parser.add_argument("x", type=float, nargs="?")
    parser.add_argument("y", type=float, nargs="?")
    parser.add_argument("z_start", type=float, nargs="?", default=None)
    parser.add_argument("--z-start", dest="z_start_opt", type=float, default=None)
    parser.add_argument("--max-hits", type=int, default=8)
    parser.add_argument("--points", default="", help="额外多点：'x1 y1; x2 y2; ...'，与位置参数二选一")
    args = parser.parse_args()
    z_start = args.z_start_opt if args.z_start_opt is not None else (args.z_start if args.z_start is not None else 4000.0)

    bsp = BSP(Path(args.bsp))
    down = Vec(0, 0, -1)

    if args.points:
        points = []
        for item in args.points.split(";"):
            item = item.strip()
            if not item:
                continue
            x_str, y_str = item.split()[:2]
            points.append((float(x_str), float(y_str)))
    else:
        points = [(args.x, args.y)]

    for px, py in points:
        print(f"--- ({px:.1f}, {py:.1f}) from z={z_start:.0f}")
        origin = Vec(px, py, z_start)
        hits = []
        for face in bsp.faces:
            normal = face.plane.normal
            denom = normal.dot(down)
            if abs(denom) < 1e-6:
                continue
            t = (face.plane.dist - normal.dot(origin)) / denom
            if t <= 0:
                continue
            point = origin + down * t
            if not point_in_face(face, point):
                continue
            verts = face_verts(face)
            bb_min = Vec(min(v.x for v in verts), min(v.y for v in verts), min(v.z for v in verts))
            bb_max = Vec(max(v.x for v in verts), max(v.y for v in verts), max(v.z for v in verts))
            hits.append((t, face.texinfo.mat, bb_min, bb_max, normal.copy()))

        for t, mat, bb_min, bb_max, normal in sorted(hits, key=lambda h: h[0])[: args.max_hits]:
            print(
                f"z={origin.z - t:8.1f} mat={mat:30s} "
                f"bbox=({bb_min.x:.0f},{bb_min.y:.0f},{bb_min.z:.0f})~"
                f"({bb_max.x:.0f},{bb_max.y:.0f},{bb_max.z:.0f}) n=({normal.x:.0f},{normal.y:.0f},{normal.z:.0f})"
            )
        if not hits:
            print("NO HIT")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
