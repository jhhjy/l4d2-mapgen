# -*- coding: utf-8 -*-
"""R136：盘点 wheat_c3 出生点周围实体、地面与静态道具。"""
from __future__ import annotations

import math
from pathlib import Path

from srctools import VMF, Vec
from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "campaign" / "wheat_c3.vmf"
BSP_PATH = ROOT / "maps" / "campaign" / "wheat_c3.bsp"


def vec(text: str, default=None):
    """解析 origin 字符串。"""
    try:
        parts = [float(x) for x in text.split()[:3]]
        return Vec(*parts)
    except Exception:
        return default


def point_in_face(face, point):
    """判断点是否落在面内。"""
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


def main():
    """输出出生点、附近实体、静态道具与地面采样。"""
    vmf = VMF.parse(str(VMF_PATH))
    spawns = [e for e in vmf.entities if str(e.get("classname", "")) == "info_player_start"]
    print("VMF spawns", len(spawns))
    for e in spawns:
        print("spawn", e.get("origin"), e.get("angles"), e.get("targetname"))
    if not spawns:
        return
    sp = vec(spawns[0].get("origin", "0 0 0"))

    print("\nENTITIES within 1800:")
    for e in vmf.entities:
        cls = str(e.get("classname", ""))
        if cls in ("worldspawn", "info_player_start"):
            continue
        o = vec(e.get("origin", ""), None)
        if o is None:
            continue
        d = (o - sp).len()
        if d <= 1800:
            print(f"{d:7.1f} {cls:30s} {o}  {e.get('targetname','')}  {e.get('model','')}")

    print("\nSTATIC PROPS within 2600:")
    props = [e for e in vmf.entities if str(e.get("classname", "")) == "prop_static"]
    for e in sorted(props, key=lambda x: (vec(x.get("origin", "0 0 0"), Vec(0, 0, 0)) - sp).len()):
        o = vec(e.get("origin", ""), None)
        if o is None:
            continue
        d = (o - sp).len()
        if d <= 2600:
            print(f"{d:7.1f} {o}  {e.get('model','')}  yaw={e.get('angles','')}")

    bsp = BSP(BSP_PATH)
    print("\nBSP props", len(bsp.props), "faces", len(bsp.faces))

    def floor_at(x, y, z_start=2200.0):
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
            if p.z < 0:
                continue
            if not point_in_face(face, p):
                continue
            if best is None or p.z > best[0]:
                best = (p.z, str(face.texinfo.mat))
        return best

    print("\nfloor samples:")
    for r in (0, 150, 300, 450, 600, 900, 1200):
        for deg in range(0, 360, 45):
            a = math.radians(deg)
            x, y = sp.x + r * math.cos(a), sp.y + r * math.sin(a)
            f = floor_at(x, y)
            print(f"r={r:4d} deg={deg:3d} ({x:.0f},{y:.0f}) floor={f}")


if __name__ == "__main__":
    main()
