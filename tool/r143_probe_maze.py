# -*- coding: utf-8 -*-
"""R143：只读探测 maze_c2 / maze_c3 出生室的墙、顶、灯与道具落点。

不写任何地图文件；用于比较两图出生室差异，决定单图单改动。
"""
from __future__ import annotations

import json
from pathlib import Path

from srctools import Vec
from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
OUT = ROOT / "reports" / "r143_maze_probe.json"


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


def cast(bsp: BSP, origin: Vec, direction: Vec, max_dist: float = 3000):
    """沿方向返回最近可视几何命中面。"""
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
    """把射线结果转成字典。"""
    if not hit:
        return None
    return {
        "distance": round(hit[0], 2),
        "point": [round(hit[1].x, 2), round(hit[1].y, 2), round(hit[1].z, 2)],
        "material": hit[2],
        "normal": [round(hit[3].x, 3), round(hit[3].y, 3), round(hit[3].z, 3)],
    }


def near(value: float, target: float, radius: float) -> bool:
    """数值是否在半径内。"""
    return abs(value - target) <= radius


def probe_map(name: str) -> dict:
    """探测一张图的出生室。"""
    bsp = BSP(str(MAPS / f"{name}.bsp"))
    spawn = None
    for ent in bsp.ents.entities:
        if ent["classname"] == "info_player_start":
            spawn = [float(x) for x in ent["origin"].split()]
            break
    if spawn is None:
        raise RuntimeError(f"{name} 缺少 info_player_start")
    # L4D2 玩家眼睛约在实体原点上方 50 单位；这里统一用出生室视角高度。
    eye = Vec(spawn[0], spawn[1], spawn[2] + 50)
    directions = {
        "up": Vec(0, 0, 1),
        "down": Vec(0, 0, -1),
        "left": Vec(-1, 0, 0),
        "right": Vec(1, 0, 0),
        "forward": Vec(0, 1, 0),
        "back": Vec(0, -1, 0),
    }
    rays = {key: fmt(cast(bsp, eye, direction)) for key, direction in directions.items()}

    # 出生室 1200 半径内的灯与道具，用于判断是否有可读光源/障碍。
    lights = []
    props = []
    for ent in bsp.ents.entities:
        cls = ent["classname"]
        if cls not in ("light", "light_spot", "light_dynamic"):
            continue
        try:
            x, y, z = [float(v) for v in ent["origin"].split()]
        except (KeyError, ValueError):
            continue
        if near(x, spawn[0], 1200) and near(y, spawn[1], 1200):
            lights.append({
                "classname": cls,
                "origin": [round(x, 2), round(y, 2), round(z, 2)],
                "light": ent.get("_light", ""),
                "brightness": ent.get("brightness", ""),
                "distance": ent.get("distance", ""),
            })
    for prop in bsp.props:
        model = str(prop.model)
        origin = prop.origin
        if near(origin.x, spawn[0], 900) and near(origin.y, spawn[1], 900):
            props.append({
                "model": model,
                "origin": [round(origin.x, 2), round(origin.y, 2), round(origin.z, 2)],
            })

    # 出生室北侧横墙沿 x 抽样，找最近南向墙面与门洞。
    wall_y = []
    for x in range(1820, 2041, 20):
        hit = cast(bsp, Vec(float(x), -200, eye.z), Vec(0, 1, 0), 500)
        wall_y.append({"x": x, "hit": fmt(hit)})

    return {
        "bsp": str(MAPS / f"{name}.bsp"),
        "bytes": (MAPS / f"{name}.bsp").stat().st_size,
        "spawn": spawn,
        "eye": [round(eye.x, 2), round(eye.y, 2), round(eye.z, 2)],
        "rays": rays,
        "lights_near": lights,
        "props_near": props,
        "north_wall_scan": wall_y,
        "entity_count": len(bsp.ents.entities),
        "static_props": len(bsp.props),
    }


def main() -> None:
    """输出两张图出生室对比。"""
    result = {name: probe_map(name) for name in ("maze_c2", "maze_c3")}
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    for name, data in result.items():
        print(f"=== {name} spawn={data['spawn']} eye={data['eye']}")
        print(json.dumps(data["rays"], ensure_ascii=False))
        print("lights", json.dumps(data["lights_near"], ensure_ascii=False))
    print("OUT", OUT)


if __name__ == "__main__":
    main()
