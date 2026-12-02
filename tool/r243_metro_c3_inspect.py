# -*- coding: utf-8 -*-
# R243 metro_c3 只读审计：列出实体关键字、大块水平地面、停车黄线与高差候选。
# 本脚本不写 VMF/BSP，只输出 JSON 与摘要，供选择单点改动使用。
from __future__ import annotations

import json
import math
import re
from collections import Counter
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "metro_c3.vmf"
OUT = ROOT / "reports" / "r243_metro_c3_inspect.json"
PLANE_RE = re.compile(r'"plane" "\(([^)]+)\) \(([^)]+)\) \(([^)]+)\)"')
MAT_RE = re.compile(r'"material" "([^"]+)"')
ENT_RE = re.compile(r"entity\s*\{")


def balanced(src: str, start: int) -> tuple[int, str]:
    """从 start 处的 { 开始，返回配对 } 后的位置和完整块。"""
    depth = 0
    for i in range(start, len(src)):
        if src[i] == "{":
            depth += 1
        elif src[i] == "}":
            depth -= 1
            if depth == 0:
                return i + 1, src[start:i + 1]
    raise ValueError("unbalanced block")


def top_keys(block: str) -> dict[str, str]:
    """只取实体块第一层键值，跳过 solid/connections 等嵌套块。"""
    if block.startswith("{") and block.endswith("}"):
        block = block[1:-1]
    out: dict[str, str] = {}
    i = depth = 0
    while i < len(block):
        ch = block[i]
        if ch == "{":
            depth += 1
            i += 1
        elif ch == "}":
            depth -= 1
            i += 1
        elif depth == 0 and ch == '"':
            # 注意：VMF 的 key 与 value 是两个相邻引号串，必须先跳过中间空白，
            # 再找 value 的结束引号；直接把第二个引号当 value 起点会错位。
            j = block.find('"', i + 1)
            if j < 0:
                break
            k = j + 1
            while k < len(block) and block[k].isspace():
                k += 1
            if k >= len(block) or block[k] != '"':
                i = k
                continue
            l = block.find('"', k + 1)
            if l < 0:
                break
            out.setdefault(block[i + 1:j], block[k + 1:l])
            i = l + 1
        else:
            i += 1
    return out


def get_entities(src: str):
    for m in ENT_RE.finditer(src):
        end, block = balanced(src, m.end() - 1)
        yield m.start(), end, block


def plane_triples(block: str) -> list[list[tuple[float, float, float]]]:
    return [[tuple(float(v) for v in p.split()) for p in triple]
            for triple in PLANE_RE.findall(block) if len(triple) == 3]


def bbox_of_points(points) -> tuple[float, ...]:
    return (min(p[0] for p in points), max(p[0] for p in points),
            min(p[1] for p in points), max(p[1] for p in points),
            min(p[2] for p in points), max(p[2] for p in points))


def horizontal_top(block: str):
    """找水平朝上的面，返回 (top_z, xmin, xmax, ymin, ymax, area)。

    只认三个点 z 相同且法线 Z 分量绝对值接近 1 的面；面积用三角形面积。
    对于长方形 brush，顶面常被拆成两个三角形，这里只取单面，用于相对比较。
    """
    best = None
    for tri in plane_triples(block):
        if max(abs(p[2] - tri[0][2]) for p in tri) > 0.01:
            continue
        ax, ay, az = tri[0]
        bx, by, bz = tri[1]
        cx, cy, cz = tri[2]
        ux, uy, uz = bx - ax, by - ay, bz - az
        vx, vy, vz = cx - ax, cy - ay, cz - az
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        length = math.sqrt(nx * nx + ny * ny + nz * nz)
        if not length or abs(nz) / length < 0.8:
            continue
        area = length / 2.0
        xs = [p[0] for p in tri]
        ys = [p[1] for p in tri]
        cand = (az, min(xs), max(xs), min(ys), max(ys), area)
        if best is None or cand[5] > best[5]:
            best = cand
    return best


def main() -> int:
    raw = VMF.read_bytes()
    src = raw.decode("utf-8")
    entities = list(get_entities(src))
    ent_ranges = [(a, b) for a, b, _ in entities]

    # 实体摘要：类名、目标名、模型名中含地铁/站台/轨道/电梯等关键字的行。
    keywords = ("metro", "train", "track", "platform", "station", "subway", "rail", "elevator", "tactile", "yellow")
    ent_rows = []
    class_counts = Counter()
    for _, _, block in entities:
        kv = top_keys(block)
        cls = kv.get("classname", "?")
        class_counts[cls] += 1
        hay = " ".join([cls, kv.get("targetname", ""), kv.get("model", ""), kv.get("message", "")]).lower()
        if any(k in hay for k in keywords):
            ent_rows.append({key: kv.get(key) for key in
                             ("classname", "targetname", "origin", "angles", "model", "spawnflags")})

    # 世界刷与实体刷统一扫描；记录所属实体类名，便于判断 func_detail。
    solids = []
    for m in re.finditer(r"solid\s*\{", src):
        s = m.start()
        owner = "world"
        for a, b, block in entities:
            if a <= s < b:
                owner = top_keys(block).get("classname", "entity")
                break
        end, block = balanced(src, m.end() - 1)
        bb = bbox_of_points([p for tri in plane_triples(block) for p in tri]) if plane_triples(block) else None
        if not bb:
            continue
        top = horizontal_top(block)
        mats = MAT_RE.findall(block)
        solids.append({
            "owner": owner,
            "bbox": [round(v, 1) for v in bb],
            "mats": sorted(set(mats)),
            "top": [round(v, 1) for v in top] if top else None,
        })

    # 大块水平地面：厚度 <= 48、顶面 z 在可玩范围、面积 >= 20,000。
    # 面积只作为筛选线索，不当作最终几何结论。
    floors = []
    for s in solids:
        bb = s["bbox"]
        if s["top"] and bb[5] - bb[4] <= 48 and bb[5] <= 500:
            area = (bb[1] - bb[0]) * (bb[3] - bb[2])
            if area >= 20000:
                floors.append({
                    "owner": s["owner"],
                    "bbox": bb,
                    "top_z": s["top"][0],
                    "area_xy": round(area, 0),
                    "mats": s["mats"],
                })

    # 黄色停车线：记录其 z 与 brush 尺寸；站台边缘若是黄线，应能在此找到同层长条。
    stripes = []
    for s in solids:
        if any("parkingstripe" in m.lower() for m in s["mats"]):
            bb = s["bbox"]
            stripes.append({
                "owner": s["owner"],
                "bbox": bb,
                "size": [round(bb[1] - bb[0], 1), round(bb[3] - bb[2], 1), round(bb[5] - bb[4], 1)],
            })

    # 高差候选：同层相邻的大地面，顶面差 18..80，平面重叠面积 > 10,000。
    # 只输出前 40 对，避免误把楼梯/电梯算成站台边缘。
    drops = []
    for i in range(len(floors)):
        for j in range(i + 1, len(floors)):
            a, b = floors[i], floors[j]
            dz = abs(a["top_z"] - b["top_z"])
            if not (18 <= dz <= 80):
                continue
            ox = min(a["bbox"][1], b["bbox"][1]) - max(a["bbox"][0], b["bbox"][0])
            oy = min(a["bbox"][3], b["bbox"][3]) - max(a["bbox"][2], b["bbox"][2])
            if ox > 100 and oy > 100:
                drops.append({"dz": round(dz, 1), "overlap": [round(ox, 1), round(oy, 1)],
                              "a": a, "b": b})

    out = {
        "round": "R243",
        "map": "metro_c3",
        "vmf_bytes": len(raw),
        "entities": len(entities),
        "class_counts": dict(sorted(class_counts.items(), key=lambda x: (-x[1], x[0]))),
        "keyword_entities": ent_rows,
        "solid_count": len(solids),
        "floors_over_20000": sorted(floors, key=lambda x: -x["area_xy"])[:80],
        "stripes": stripes[:80],
        "stripe_count": len(stripes),
        "drops": sorted(drops, key=lambda x: (-x["overlap"][0] * x["overlap"][1], x["dz"]))[:40],
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k not in
                      ("floors_over_20000", "keyword_entities", "drops", "stripes")},
                     ensure_ascii=False, indent=2))
    print("KEYWORD_ENTITIES:")
    for e in ent_rows[:40]:
        print(json.dumps(e, ensure_ascii=False))
    print("TOP_FLOORS:")
    for f in out["floors_over_20000"][:30]:
        print(json.dumps(f, ensure_ascii=False))
    print("STRIPES:")
    for s in stripes[:20]:
        print(json.dumps(s, ensure_ascii=False))
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
