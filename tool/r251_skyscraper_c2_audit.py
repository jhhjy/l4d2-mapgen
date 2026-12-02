# -*- coding: utf-8 -*-
"""R251：skyscraper_c2 屋顶/街面层次只读审计。

目的：
1. 解析 VMF 内全部 solid 的包围盒、顶面与材质，统计不同高度的可行走面；
2. 找出出生屋顶、街面、上层平台之间的高差和可加低台的安全空地；
3. 输出全图俯视图与出生区局部俯视图，供选点；
4. 只读，不写 VMF/BSP。
"""
from __future__ import annotations

import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "campaign" / "skyscraper_c2.vmf"
OUT_JSON = ROOT / "reports" / "r251_skyscraper_c2_roof_audit.json"
OUT_PNG = ROOT / "reports" / "r251_skyscraper_c2_topdown.png"
OUT_LOCAL = ROOT / "reports" / "r251_skyscraper_c2_spawn_topdown.png"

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


def plane_normal(triple):
    """从 plane 的三点求单位法线；兼容 regex findall 已拆分出的三元组。"""
    if isinstance(triple, tuple):
        triple = " ".join(f"({p})" for p in triple)
    pts = [tuple(float(v) for v in p.split()) for p in re.findall(r"\(([^)]+)\)", triple)]
    if len(pts) != 3:
        return None
    a, b, c = pts
    u = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    v = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    n = (u[1] * v[2] - u[2] * v[1],
         u[2] * v[0] - u[0] * v[2],
         u[0] * v[1] - u[1] * v[0])
    ln = math.sqrt(sum(x * x for x in n))
    if ln <= 0:
        return None
    return tuple(x / ln for x in n)


def parse_solids(src: str):
    """提取全部 solid 的包围盒、材质、面法线与 id。"""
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
        normals = [n for n in (plane_normal(t) for t in planes) if n]
        mats = MAT_RE.findall(block)
        id_m = ID_RE.search(block)
        rows.append({
            "id": int(id_m.group(1)) if id_m else None,
            "bbox": [round(x, 2) for x in bb],
            "size": [round(bb[1] - bb[0], 2), round(bb[3] - bb[2], 2), round(bb[5] - bb[4], 2)],
            "top_z": round(bb[5], 2),
            "min_z": round(bb[4], 2),
            "materials": sorted(set(mats)),
            "has_up_face": any(n[2] > 0.7 for n in normals),
            "has_down_face": any(n[2] < -0.7 for n in normals),
            "has_horizontal_face": any(abs(n[2]) > 0.7 for n in normals),
        })
    return rows


def parse_entities(src: str, world_end: int):
    """解析 top-level entity 块，保留 classname/origin/angles/targetname/model。"""
    ents = []
    for m in re.finditer(r"^\s*entity\s*\{", src[world_end:], re.MULTILINE):
        s = world_end + m.start()
        ob = src.index("{", s)
        e = block_end(src, ob)
        block = src[s:e]
        vals = {}
        for key in ("classname", "origin", "angles", "targetname", "model", "spawnflags"):
            km = re.search(rf'"{key}" "([^"]*)"', block)
            if km:
                vals[key] = km.group(1)
        if vals.get("classname"):
            ents.append(vals)
    return ents


def area(s):
    return s["size"][0] * s["size"][1]


def is_walkable_top(s):
    """粗略判断可作为可站立面：薄板、有水平面、非 tools 材质。

    这里不能用 has_up_face：VMF 面的三点点序会让同一顶面出现正/负法线，
    早期审计因此只剩 2 个“可行走面”。改用“存在水平面 + 薄板体积”做保守筛选。
    """
    if not s["has_horizontal_face"]:
        return False
    if s["size"][2] > 96:
        return False
    if all(m.lower().startswith("tools/") for m in s["materials"]):
        return False
    return area(s) >= 1024


def draw_topdown(solids, ents, path, title, bounds=None, xr=None, yr=None):
    """画全图或局部俯视图：地板按高度染色，墙体深灰，出生/门标点。"""
    if bounds is None:
        all_b = [s["bbox"] for s in solids]
        minx = min(b[0] for b in all_b)
        maxx = max(b[1] for b in all_b)
        miny = min(b[2] for b in all_b)
        maxy = max(b[3] for b in all_b)
    else:
        minx, maxx, miny, maxy = bounds
    pad = 64 if xr is None else 32
    scale = min(1800 / max(1, maxx - minx), 1200 / max(1, maxy - miny), 3.0)
    W = int((maxx - minx + pad * 2) * scale)
    H = int((maxy - miny + pad * 2) * scale)
    img = Image.new("RGB", (W, H), (16, 16, 20))
    d = ImageDraw.Draw(img)

    # 高度分色：低处深蓝，高处浅蓝；同一高度稳定。
    zvals = sorted({round(s["top_z"]) for s in solids if is_walkable_top(s)})
    palette = {}
    for i, z in enumerate(zvals):
        t = i / max(1, len(zvals) - 1)
        palette[z] = (int(50 + 110 * t), int(75 + 120 * t), int(100 + 130 * t))

    def px(x, y):
        return ((x - minx + pad) * scale, (y - miny + pad) * scale)

    def inside(b):
        return not (b[1] < minx or b[0] > maxx or b[3] < miny or b[2] > maxy)

    for s in sorted([s for s in solids if is_walkable_top(s)], key=lambda s: s["top_z"]):
        b = s["bbox"]
        if not inside(b):
            continue
        z = min(palette.keys(), key=lambda k: abs(k - s["top_z"])) if palette else 0
        x0, y0 = px(b[0], b[2])
        x1, y1 = px(b[1], b[3])
        d.rectangle([x0, y0, x1, y1], fill=palette.get(z, (90, 120, 150)), outline=(20, 20, 24))
    # 墙体：从低处起、高度 >= 64、窄条；只画与当前范围相交的。
    for s in solids:
        b = s["bbox"]
        if not inside(b):
            continue
        if s["min_z"] <= 16 and s["size"][2] >= 64 and min(s["size"][0], s["size"][1]) <= 72 and area(s) >= 256:
            x0, y0 = px(b[0], b[2])
            x1, y1 = px(b[1], b[3])
            d.rectangle([x0, y0, x1, y1], fill=(40, 40, 46), outline=(72, 72, 80))
    # 实体点。
    colors = {
        "info_player_start": (255, 225, 60),
        "func_door": (225, 60, 55),
        "func_door_rotating": (225, 60, 55),
        "trigger_changelevel": (255, 120, 220),
        "prop_dynamic": (80, 230, 160),
    }
    for e in ents:
        c = colors.get(e.get("classname"))
        if not c or not e.get("origin"):
            continue
        try:
            x, y, z = [float(v) for v in e["origin"].split()]
        except ValueError:
            continue
        if not (minx - 16 <= x <= maxx + 16 and miny - 16 <= y <= maxy + 16):
            continue
        cx, cy = px(x, y)
        d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=c, outline=(0, 0, 0))
        d.text((cx + 5, cy - 5), e["classname"].replace("info_player_", "P_").replace("func_", ""), fill=c)

    # 512 单位网格。
    for gx in range(int(math.floor(minx / 512) * 512), int(maxx) + 512, 512):
        if xr and not (xr[0] <= gx <= xr[1]):
            continue
        gx0, gy0 = px(gx, miny)
        gx1, gy1 = px(gx, maxy)
        d.line([gx0, gy0, gx1, gy1], fill=(45, 45, 52))
        d.text((gx0 + 2, H - 18), str(gx), fill=(190, 190, 190))
    for gy in range(int(math.floor(miny / 512) * 512), int(maxy) + 512, 512):
        if yr and not (yr[0] <= gy <= yr[1]):
            continue
        gx0, gy0 = px(minx, gy)
        gx1, gy1 = px(maxx, gy)
        d.line([gx0, gy0, gx1, gy1], fill=(45, 45, 52))
        d.text((4, gy0 - 14), str(gy), fill=(190, 190, 190))

    d.text((12, 10), title, fill=(240, 240, 240))
    d.text((12, 28), f"x {minx:.0f}..{maxx:.0f}  y {miny:.0f}..{maxy:.0f}  z levels={zvals[:12]}", fill=(220, 220, 220))
    img.save(path)
    return {"path": str(path), "size": [W, H], "z_levels": zvals}


def main() -> int:
    raw = VMF_PATH.read_bytes()
    src = raw.decode("utf-8")
    world = find_named_block(src, "world")
    if world is None:
        raise RuntimeError("找不到 world 块")
    _, we, wtxt = world
    # 只取 world 内部所有 solid，避免把 entity 里 brush 重复计两次。
    solids = parse_solids(wtxt)
    ents = parse_entities(src, we)

    walkable = [s for s in solids if is_walkable_top(s)]
    floor_z = Counter(round(s["top_z"]) for s in walkable)
    # 出生点必须来自实体，优先使用 info_player_start。
    spawn_ents = [e for e in ents if e.get("classname") == "info_player_start" and e.get("origin")]
    spawn = None
    if spawn_ents:
        spawn = [float(v) for v in spawn_ents[0]["origin"].split()]

    # 统计大面积可站立面，按 z 分组，找屋顶、街面、上层平台。
    by_z = defaultdict(list)
    for s in walkable:
        if area(s) >= 2048:
            by_z[round(s["top_z"])].append(s)
    level_summary = []
    for z, rows in sorted(by_z.items()):
        rows.sort(key=area, reverse=True)
        level_summary.append({
            "z": z,
            "count": len(rows),
            "total_area": round(sum(area(s) for s in rows), 1),
            "largest": rows[:3],
            "materials": dict(Counter(m for s in rows for m in s["materials"]).most_common(12)),
        })

    # 找出 z=376 附近的大块顶面：这是出生屋顶。
    roof = [s for s in walkable if abs(s["top_z"] - 376) <= 8]
    roof.sort(key=area, reverse=True)

    # 出生点 1200 单位范围的可站立面与障碍，给局部图。
    local_bounds = None
    obstacles_local = []
    if spawn:
        sx, sy, sz = spawn
        local_bounds = (sx - 1200, sx + 1200, sy - 1000, sy + 1000)
        for s in solids:
            b = s["bbox"]
            if b[1] < local_bounds[0] or b[0] > local_bounds[1] or b[3] < local_bounds[2] or b[2] > local_bounds[3]:
                continue
            if s["size"][2] >= 24 and s["min_z"] < sz - 16 and area(s) >= 256:
                obstacles_local.append(s)

    topdown = draw_topdown(solids, ents, OUT_PNG, f"skyscraper_c2 all solids={len(solids)} walkable={len(walkable)}")
    local = None
    if local_bounds:
        local = draw_topdown(solids, ents, OUT_LOCAL, f"skyscraper_c2 spawn={spawn} local", bounds=local_bounds,
                             xr=(local_bounds[0], local_bounds[1]), yr=(local_bounds[2], local_bounds[3]))

    # 出生点周围的地面/屋顶实体与墙，便于检查落点。
    nearby = []
    if spawn:
        sx, sy, sz = spawn
        for s in solids:
            b = s["bbox"]
            cx = (b[0] + b[1]) / 2
            cy = (b[2] + b[3]) / 2
            if (cx - sx) ** 2 + (cy - sy) ** 2 <= 1200 ** 2 and abs(s["top_z"] - sz) <= 160:
                nearby.append(s)
        nearby.sort(key=lambda s: (s["top_z"], -area(s)))

    # 出生屋顶区域内的实体：用于避开已有长椅/锥桶/武器/灯，不靠截图猜。
    roof_entities = []
    for e in ents:
        if not e.get("origin"):
            continue
        try:
            x, y, z = [float(v) for v in e["origin"].split()]
        except ValueError:
            continue
        if -3170 <= x <= -2635 and -470 <= y <= 60 and 300 <= z <= 620:
            roof_entities.append(e)

    audit = {
        "round": "R251",
        "map": "skyscraper_c2",
        "vmf": {
            "path": str(VMF_PATH),
            "bytes": len(raw),
            "sha256": __import__("hashlib").sha256(raw).hexdigest().upper(),
            "world_solids": len(solids),
            "walkable_top": len(walkable),
            "floor_z_counts": dict(sorted(floor_z.items())),
            "bounds": {
                "x": [min(s["bbox"][0] for s in solids), max(s["bbox"][1] for s in solids)],
                "y": [min(s["bbox"][2] for s in solids), max(s["bbox"][3] for s in solids)],
                "z": [min(s["min_z"] for s in solids), max(s["top_z"] for s in solids)],
            },
        },
        "spawn": spawn,
        "spawn_entity": spawn_ents[0] if spawn_ents else None,
        "levels": level_summary,
        "roof_z376": roof[:30],
        "roof_area_total": round(sum(area(s) for s in roof), 1),
        "nearby_solids": nearby[:60],
        "roof_entities": roof_entities,
        "local_obstacles": obstacles_local[:80],
        "entity_counts": dict(Counter(e["classname"] for e in ents).most_common()),
        "doors": [e for e in ents if e.get("classname") in {"func_door", "func_door_rotating"}],
        "changelevels": [e for e in ents if e.get("classname") == "trigger_changelevel"],
        "topdown": topdown,
        "spawn_topdown": local,
    }
    OUT_JSON.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps({
        "vmf_bytes": len(raw), "sha256": audit["vmf"]["sha256"],
        "solids": len(solids), "walkable": len(walkable),
        "bounds": audit["vmf"]["bounds"],
        "floor_z_counts": audit["vmf"]["floor_z_counts"],
        "spawn": spawn,
        "roof_area_total": audit["roof_area_total"],
        "topdown": topdown["path"], "spawn_topdown": local["path"] if local else None,
    }, ensure_ascii=False, indent=2))
    print("LEVELS")
    for lv in level_summary:
        print(lv["z"], lv["count"], lv["total_area"], lv["materials"])
        for s in lv["largest"]:
            print("  ", s["id"], s["bbox"], s["size"], s["materials"])
    print("ROOF z376")
    for s in roof[:15]:
        print(s["id"], s["bbox"], s["size"], s["materials"])
    print("SPAWN NEARBY")
    for s in nearby[:20]:
        print(s["id"], s["bbox"], s["size"], s["materials"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
