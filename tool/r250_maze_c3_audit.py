# -*- coding: utf-8 -*-
"""R250：maze_c3 只读几何审计。

目的：
1. 不依赖 srctools 的严格实体解析，直接从 VMF 的 world 块提取 solid 包围盒；
2. 找出大块地板、长直通道、墙体与出生/终点实体；
3. 输出俯视图，供人工判断 U 型折返台阶的落点是否安全。

本脚本只读，不写 VMF/BSP。
"""
from __future__ import annotations

import json
import math
import re
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "campaign" / "maze_c3.vmf"
OUT_JSON = ROOT / "reports" / "r250_maze_c3_geometry_audit.json"
OUT_PNG = ROOT / "reports" / "r250_maze_c3_topdown.png"

PLANE_RE = re.compile(r'"plane" "\(([^)]+)\) \(([^)]+)\) \(([^)]+)\)"')
MAT_RE = re.compile(r'"material" "([^"]+)"')
ID_RE = re.compile(r'"id" "([0-9]+)"')


def block_end(src: str, open_brace: int) -> int:
    """从 { 开始做括号配对，返回对应 } 之后的位置。"""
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


def find_named_block(src: str, name: str, start: int = 0):
    """查找 name { ... } 块，返回 (start, end, text)。"""
    m = re.search(rf"\b{name}\s*\{{", src[start:])
    if not m:
        return None
    s = start + m.start()
    ob = src.index("{", s)
    e = block_end(src, ob)
    return s, e, src[s:e]


def parse_solids(src: str):
    """提取全部 solid 的包围盒、材质与面信息。"""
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
        # 每个面的法线：用三点叉积，判断是否有朝上的大面。
        faces = []
        for triple in planes:
            a, b, c = [tuple(float(v) for v in p.split()) for p in triple]
            u = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
            v = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
            n = (u[1] * v[2] - u[2] * v[1],
                 u[2] * v[0] - u[0] * v[2],
                 u[0] * v[1] - u[1] * v[0])
            ln = math.sqrt(sum(x * x for x in n))
            if ln > 0:
                n = tuple(x / ln for x in n)
            faces.append(n)
        mats = MAT_RE.findall(block)
        id_m = ID_RE.search(block)
        rows.append({
            "id": int(id_m.group(1)) if id_m else None,
            "bbox": [round(x, 2) for x in bb],
            "size": [round(bb[1] - bb[0], 2), round(bb[3] - bb[2], 2), round(bb[5] - bb[4], 2)],
            "top_z": round(bb[5], 2),
            "min_z": round(bb[4], 2),
            "materials": sorted(set(mats)),
            "has_up_face": any(n[2] > 0.7 for n in faces),
            "has_down_face": any(n[2] < -0.7 for n in faces),
        })
    return rows


def main() -> int:
    raw = VMF_PATH.read_bytes()
    src = raw.decode("utf-8")
    world = find_named_block(src, "world")
    if world is None:
        raise RuntimeError("找不到 world 块")
    ws, we, wtxt = world
    solids = parse_solids(wtxt)

    # 只保留地面可行走薄板；墙基、门楣和墙顶不算地板。
    floor_mats = ("floor", "ground", "asphalt", "tile", "dirt", "sand")
    floors = [s for s in solids
              if s["size"][2] <= 48 and s["top_z"] <= 64 and s["has_up_face"]
              and s["size"][0] * s["size"][1] >= 4096
              and any(any(k in m.lower() for k in floor_mats) for m in s["materials"])
              and not any(m.lower().startswith("tools/") for m in s["materials"])]
    floors.sort(key=lambda s: s["size"][0] * s["size"][1], reverse=True)
    floor_z = Counter(round(s["top_z"]) for s in floors)

    # 墙体：从地面起、够高、够窄；用于识别迷宫通道边界。
    walls = [s for s in solids if s["min_z"] <= 16 and s["size"][2] >= 64
             and min(s["size"][0], s["size"][1]) <= 72
             and not any(m.lower().startswith("tools/") for m in s["materials"])]

    # 实体：只看顶层 entity 的 classname/origin/targetname/model。
    ents = []
    for m in re.finditer(r"^\s*entity\s*\{", src[we:], re.MULTILINE):
        s = we + m.start()
        ob = src.index("{", s)
        e = block_end(src, ob)
        block = src[s:e]
        cls = re.search(r'"classname" "([^"]+)"', block)
        org = re.search(r'"origin" "([^"]+)"', block)
        tgt = re.search(r'"targetname" "([^"]+)"', block)
        mdl = re.search(r'"model" "([^"]+)"', block)
        if cls:
            ents.append({
                "classname": cls.group(1),
                "origin": org.group(1) if org else None,
                "targetname": tgt.group(1) if tgt else None,
                "model": mdl.group(1) if mdl else None,
            })

    # 画俯视图：地板按高度分色，墙体深灰；坐标系直接映射。
    all_b = [s["bbox"] for s in solids]
    minx = min(b[0] for b in all_b)
    maxx = max(b[1] for b in all_b)
    miny = min(b[2] for b in all_b)
    maxy = max(b[3] for b in all_b)
    pad = 64
    scale = min(1800 / max(1, maxx - minx), 1200 / max(1, maxy - miny), 3.0)
    W = int((maxx - minx + pad * 2) * scale)
    H = int((maxy - miny + pad * 2) * scale)
    img = Image.new("RGB", (W, H), (16, 16, 20))
    d = ImageDraw.Draw(img)

    palette = {
        0: (72, 96, 120), 32: (88, 110, 132), 64: (100, 124, 146),
        96: (112, 138, 160), 128: (124, 152, 174), 160: (136, 164, 186),
        192: (148, 176, 198), 224: (160, 188, 210), 256: (172, 200, 222),
    }

    def px(x, y):
        return ((x - minx + pad) * scale, (y - miny + pad) * scale)

    for s in sorted(floors, key=lambda s: s["top_z"]):
        b = s["bbox"]
        key = min(palette, key=lambda k: abs(k - s["top_z"]))
        x0, y0 = px(b[0], b[2])
        x1, y1 = px(b[1], b[3])
        d.rectangle([x0, y0, x1, y1], fill=palette[key], outline=(20, 20, 24))
    for s in walls:
        b = s["bbox"]
        x0, y0 = px(b[0], b[2])
        x1, y1 = px(b[1], b[3])
        d.rectangle([x0, y0, x1, y1], fill=(42, 42, 48), outline=(70, 70, 78))
    # 门、出生点、幸存者位置：用醒目标记，便于判断折返台阶的落点。
    for e in ents:
        if e["origin"] and e["classname"] in {"func_door", "func_door_rotating"}:
            try:
                x, y, z = [float(v) for v in e["origin"].split()]
            except ValueError:
                continue
            cx, cy = px(x, y)
            d.rectangle([cx - 4, cy - 4, cx + 4, cy + 4], fill=(220, 70, 60), outline=(0, 0, 0))
            d.text((cx + 5, cy - 5), e["classname"].replace("func_door", "D"), fill=(255, 170, 160))
    # 网格与坐标标注，每 512 单位一格。
    for gx in range(int(math.floor(minx / 512) * 512), int(maxx) + 512, 512):
        gx0, gy0 = px(gx, miny)
        gx1, gy1 = px(gx, maxy)
        d.line([gx0, gy0, gx1, gy1], fill=(45, 45, 52))
        d.text((gx0 + 2, H - 18), str(gx), fill=(190, 190, 190))
    for gy in range(int(math.floor(miny / 512) * 512), int(maxy) + 512, 512):
        gx0, gy0 = px(minx, gy)
        gx1, gy1 = px(maxx, gy)
        d.line([gx0, gy0, gx1, gy1], fill=(45, 45, 52))
        d.text((4, gy0 - 14), str(gy), fill=(190, 190, 190))
    # 出生/终点实体打点。
    for e in ents:
        if e["origin"] and e["classname"] in {"info_player_start", "info_player_chaos", "trigger_multiple"}:
            try:
                x, y, z = [float(v) for v in e["origin"].split()]
            except ValueError:
                continue
            cx, cy = px(x, y)
            d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=(255, 220, 80), outline=(0, 0, 0))
            d.text((cx + 6, cy - 6), e["classname"].replace("info_player_", "P_"), fill=(255, 240, 180))

    d.text((12, 10), f"maze_c3 world solids={len(solids)} floors={len(floors)} walls={len(walls)}",
           fill=(240, 240, 240))
    d.text((12, 28), f"x {minx:.0f}..{maxx:.0f}  y {miny:.0f}..{maxy:.0f}  z floors={dict(floor_z)}",
           fill=(220, 220, 220))
    img.save(OUT_PNG)

    audit = {
        "round": "R250",
        "map": "maze_c3",
        "vmf": {
            "path": str(VMF_PATH),
            "bytes": len(raw),
            "world_solids": len(solids),
            "floors": len(floors),
            "walls": len(walls),
            "bounds": {"x": [minx, maxx], "y": [miny, maxy]},
            "floor_z_counts": dict(sorted(floor_z.items())),
        },
        "top_floors": floors[:40],
        "walls": walls,
        "entities": ents,
        "entity_counts": dict(Counter(e["classname"] for e in ents)),
        "topdown_png": str(OUT_PNG),
    }
    OUT_JSON.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "solids": len(solids), "floors": len(floors), "walls": len(walls),
        "bounds": audit["vmf"]["bounds"], "floor_z_counts": audit["vmf"]["floor_z_counts"],
        "entity_counts": audit["entity_counts"],
    }, ensure_ascii=False, indent=2))
    print("TOP_FLOORS")
    for s in floors[:20]:
        print(s["id"], s["bbox"], s["size"], s["top_z"], s["materials"])
    print("PLAYER_START")
    for e in ents:
        if e["classname"] in {"info_player_start", "info_player_chaos"}:
            print(e)
    print("TOP_DOWN", OUT_PNG)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

