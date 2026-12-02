# -*- coding: utf-8 -*-
"""R250：c3 柱后候选段净空扫描。

把 y2000..3000、x1650..2150 区域里所有从地面起、高于 24 的 solid 和
武器/道具点实体列出，并枚举 288×240 的候选矩形，帮助选择不压柱、
不压武器/道具的低矮侧台落点。只读。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "campaign" / "maze_c3.vmf"
OUT = ROOT / "reports" / "r250_maze_c3_clear_scan.json"
PLANE_RE = re.compile(r'"plane" "\(([^)]+)\) \(([^)]+)\) \(([^)]+)\)"')
MAT_RE = re.compile(r'"material" "([^"]+)"')
CLASS_RE = re.compile(r'"classname" "([^"]+)"')
ORIGIN_RE = re.compile(r'"origin" "([^"]+)"')
TARGET_RE = re.compile(r'"targetname" "([^"]+)"')


def block_end(src: str, open_brace: int) -> int:
    """从 { 开始做括号配对，返回 } 之后位置。"""
    depth = 0
    in_quote = False
    esc = False
    for i in range(open_brace, len(src)):
        ch = src[i]
        if in_quote:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_quote = False
            continue
        if ch == '"':
            in_quote = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i + 1
    raise ValueError("VMF 括号不配对")


def parse_solids(src: str):
    """提取 solid bbox/material。"""
    rows = []
    for m in re.finditer(r"\bsolid\s*\{", src):
        s = m.start()
        ob = src.index("{", s)
        e = block_end(src, ob)
        block = src[s:e]
        planes = PLANE_RE.findall(block)
        if len(planes) != 6:
            continue
        pts = [tuple(float(v) for v in p.split()) for triple in planes for p in triple]
        bb = (min(p[0] for p in pts), max(p[0] for p in pts),
              min(p[1] for p in pts), max(p[1] for p in pts),
              min(p[2] for p in pts), max(p[2] for p in pts))
        mats = [m.lower() for m in MAT_RE.findall(block)]
        if any(m.startswith("tools/") for m in mats):
            continue
        rows.append({"bbox": bb, "materials": sorted(set(mats))})
    return rows


def parse_entities(src: str):
    """提取点实体 class/origin/target。"""
    rows = []
    for m in re.finditer(r"\bentity\s*\{", src):
        s = m.start()
        ob = src.index("{", s)
        e = block_end(src, ob)
        block = src[s:e]
        cls = CLASS_RE.search(block)
        org = ORIGIN_RE.search(block)
        tgt = TARGET_RE.search(block)
        if cls and org:
            try:
                x, y, z = (float(v) for v in org.group(1).split())
            except ValueError:
                continue
            rows.append({"classname": cls.group(1), "origin": (x, y, z),
                         "targetname": tgt.group(1) if tgt else ""})
    return rows


def rect_hits_solid(rect, solid):
    """矩形与 solid 在 x/y 上是否真实相交。"""
    x0, x1, y0, y1 = rect
    b = solid["bbox"]
    return min(x1, b[1]) - max(x0, b[0]) > 0.5 and min(y1, b[3]) - max(y0, b[2]) > 0.5


def main() -> int:
    """打印候选区障碍，并枚举净空矩形。"""
    src = VMF_PATH.read_bytes().decode("utf-8")
    solids = parse_solids(src)
    entities = parse_entities(src)
    region_solids = []
    for s in solids:
        b = s["bbox"]
        if b[4] <= 16 and b[5] >= 24 and b[5] - b[4] >= 24 \
                and b[0] >= 1600 and b[1] <= 2200 and b[3] >= 1950 and b[2] <= 3050:
            region_solids.append({"bbox": [round(v) for v in b], "materials": s["materials"]})
    region_entities = []
    for e in entities:
        x, y, z = e["origin"]
        if 1600 <= x <= 2200 and 1950 <= y <= 3050 and e["classname"].startswith(
                ("prop_", "weapon_", "item_", "info_player", "info_director", "env_")):
            region_entities.append({"classname": e["classname"], "origin": [x, y, z],
                                    "targetname": e["targetname"]})

    candidates = []
    for cx in (1888, 1920, 1856, 1808):
        for cy in range(2050, 2850, 32):
            w = 288
            d = 240
            rect = (cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2)
            bad_s = [s["bbox"] for s in solids
                     if s["bbox"][4] <= 16 and s["bbox"][5] >= 24
                     and rect_hits_solid(rect, s)]
            bad_e = [e for e in region_entities
                     if rect[0] <= e["origin"][0] <= rect[1] and rect[2] <= e["origin"][1] <= rect[3]]
            if not bad_s and not bad_e:
                candidates.append({"center": [cx, cy], "rect": [round(v) for v in rect]})
    print("REGION_SOLIDS")
    for s in region_solids:
        print(s)
    print("REGION_ENTITIES")
    for e in region_entities:
        print(e)
    print("CLEAR_RECTS")
    for c in candidates[:40]:
        print(c)
    print("CLEAR_COUNT", len(candidates))
    OUT.write_text(json.dumps({
        "round": "R250", "map": "maze_c3",
        "region_solids": region_solids,
        "region_entities": region_entities,
        "candidates": candidates,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
