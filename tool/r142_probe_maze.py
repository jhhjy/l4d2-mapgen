# -*- coding: utf-8 -*-
"""R142：maze_alone 出生走道的天花板/侧墙/现有灯具落点只读探测。

不写任何地图文件；用于确定可见灯具的悬挂高度和墙面位置。
"""
from __future__ import annotations

import json
from pathlib import Path

from srctools import Vec
from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP_PATH = ROOT / "maps" / "maze_alone.bsp"
OUT = ROOT / "reports" / "r142_maze_alone_probe.json"


def face_verts(face):
    """把面边表拆成顶点，去重。"""
    out = []
    for edge in face.edges:
        for v in (edge.a, edge.b):
            if all((v - old).len() > 1e-3 for old in out):
                out.append(v)
    return out


def point_in_face(face, point: Vec) -> bool:
    """把面投影到主轴二维平面，做点在多边形内判断。"""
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


def cast(bsp: BSP, origin: Vec, direction: Vec, max_dist: float = 2500):
    """沿方向返回最近的可视几何命中面（排除工具/触发/天空）。"""
    best = None
    for face in bsp.faces:
        n = face.plane.normal
        mat = str(face.texinfo.mat).lower()
        if mat.startswith("tools/") or "trigger" in mat or "skybox" in mat:
            continue
        denom = n.dot(direction)
        if abs(denom) < 1e-6:
            continue
        t = (face.plane.dist - n.dot(origin)) / denom
        if t <= 0 or t > max_dist:
            continue
        p = origin + direction * t
        if not point_in_face(face, p):
            continue
        if best is None or t < best[0]:
            best = (t, p, str(face.texinfo.mat), n)
    return best


def fmt(hit):
    """把射线结果转成可打印字典。"""
    if not hit:
        return None
    return {
        "distance": round(hit[0], 2),
        "point": [round(hit[1].x, 2), round(hit[1].y, 2), round(hit[1].z, 2)],
        "material": hit[2],
        "normal": [round(hit[3].x, 3), round(hit[3].y, 3), round(hit[3].z, 3)],
    }


def main() -> None:
    """从出生点上方、左右侧各打几条射线，输出结构化结果。"""
    bsp = BSP(str(BSP_PATH))
    origins = {
        "spawn_eye": Vec(1920, -200, 62),
        "spawn_ahead": Vec(1920, -60, 62),
        "spawn_mid": Vec(1920, 60, 62),
    }
    probes = {}
    for label, org in origins.items():
        probes[label] = {
            "up": fmt(cast(bsp, org, Vec(0, 0, 1))),
            "down": fmt(cast(bsp, org, Vec(0, 0, -1))),
            "left": fmt(cast(bsp, org, Vec(-1, 0, 0))),
            "right": fmt(cast(bsp, org, Vec(1, 0, 0))),
            "forward": fmt(cast(bsp, org, Vec(0, 1, 0))),
        }
    # 现有出生区灯具的位置，只读回显。
    lights = []
    for ent in bsp.ents.entities:
        if ent["classname"] != "light":
            continue
        try:
            x, y, z = [float(v) for v in ent["origin"].split()]
        except (KeyError, ValueError):
            continue
        if abs(x - 1920) < 900 and abs(y + 200) < 900:
            lights.append({"origin": [x, y, z], "light": ent.get("_light", "")})
    result = {
        "bsp": str(BSP_PATH),
        "bsp_bytes": BSP_PATH.stat().st_size,
        "probes": probes,
        "spawn_lights": lights,
        "light_count": sum(1 for e in bsp.ents.entities if e["classname"] == "light"),
        "total_entities": len(bsp.ents.entities),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
