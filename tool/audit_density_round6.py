# -*- coding: utf-8 -*-
"""只读：估算 11 图平面范围与 prop_* 实体密度，辅助第六批选图。"""
from __future__ import annotations

import re
import struct
from pathlib import Path

from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = {
    "skyscraper_c1": ROOT / "maps" / "campaign" / "skyscraper_c1.bsp",
    "skyscraper_c2": ROOT / "maps" / "campaign" / "skyscraper_c2.bsp",
    "skyscraper_c3": ROOT / "maps" / "campaign" / "skyscraper_c3.bsp",
    "metro_c1": ROOT / "maps" / "campaign" / "metro_c1.bsp",
    "metro_c2": ROOT / "maps" / "campaign" / "metro_c2.bsp",
    "metro_c3": ROOT / "maps" / "campaign" / "metro_c3.bsp",
    "maze_alone": ROOT / "maps" / "maze_alone.bsp",
    "island_c1": ROOT / "maps" / "campaign" / "island_c1.bsp",
    "island_c2": ROOT / "maps" / "campaign" / "island_c2.bsp",
    "island_c3": ROOT / "maps" / "campaign" / "island_c3.bsp",
    "wheat_c1": ROOT / "maps" / "campaign" / "wheat_c1.bsp",
}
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


def prop_stats(path: Path) -> tuple[int, int, float]:
    """返回 prop 总数、独特模型数、平面包围盒面积。"""
    data = path.read_bytes()
    off, length, _ver, _four = struct.unpack_from("<iii4s", data, 12)
    text = data[off:off + length].decode("latin-1", "replace")
    props = []
    for match in BLOCK_RE.finditer(text):
        block = match.group(0)
        if not get(block, "classname").startswith("prop_"):
            continue
        props.append(get(block, "model"))
    bsp = BSP(path)
    xs, ys = [], []
    for face in bsp.faces:
        for vert in face_verts(face):
            xs.append(vert.x)
            ys.append(vert.y)
    area = (max(xs) - min(xs)) * (max(ys) - min(ys)) if xs else 0.0
    return len(props), len(set(props)), area


for name, path in MAPS.items():
    count, unique, area = prop_stats(path)
    density = area / count if count else 0.0
    print(f"{name:14s} props={count:3d} unique={unique:2d} area={area:,.0f} area/prop={density:,.0f}")
