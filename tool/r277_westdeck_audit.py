# -*- coding: utf-8 -*-
"""R277：只读解析 maze_c3 西台北侧入口区的所有 solid（含 func_detail 等 brush 实体）。

做法：按行扫描花括号层级，记录每个 solid 的祖先块名与所属实体 classname，
再输出 bbox / 顶面 z / 材质 / id；同时列出该区域内实体（origin 命中）。
不修改 VMF/BSP/NAV；解析前只在内存里把 CRLF 归一化成 LF。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_c3.vmf"
OUT = ROOT / "reports" / "r277_westdeck_brush_audit.json"

PLANE_RE = re.compile(
    r'"plane"\s+"\(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\)"'
)
MAT_RE = re.compile(r'"material"\s+"([^"]+)"')
KV_RE = re.compile(r'^\s*"([^"]+)"\s+"([^"]*)"\s*$')
ID_RE = re.compile(r'^\s*"id"\s+"(\d+)"\s*$')

# 关注区域：西台 x1696..1840 / y1468..1600 / z24，北侧台阶在其北
BOX = {"x": (1640.0, 1920.0), "y": (1330.0, 1660.0), "z": (-8.0, 80.0)}


def parse_blocks(lines):
    """返回 [(kind, start, end, ancestors)]，按行扫描花括号层级。"""
    blocks = []
    stack = []  # (kind, start)
    pending = None
    for i, line in enumerate(lines):
        s = line.strip()
        if s == "{":
            kind = pending or "?"
            stack.append((kind, i - 1))
        elif s == "}":
            if stack:
                kind, start = stack.pop()
                blocks.append((kind, start, i, [k for k, _ in stack]))
        elif s:
            pending = s
    return blocks


def planes_of(block_text: str):
    out = []
    for m in PLANE_RE.finditer(block_text):
        v = [float(x) for x in m.groups()]
        p1, p2, p3 = (v[0], v[1], v[2]), (v[3], v[4], v[5]), (v[6], v[7], v[8])
        ax, ay, az = p2[0] - p1[0], p2[1] - p1[1], p2[2] - p1[2]
        bx, by, bz = p3[0] - p1[0], p3[1] - p1[1], p3[2] - p1[2]
        nx, ny, nz = ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx
        ln = (nx * nx + ny * ny + nz * nz) ** 0.5
        if ln > 0:
            nx, ny, nz = nx / ln, ny / ln, nz / ln
        out.append({"p": [p1, p2, p3], "n": [nx, ny, nz]})
    return out


def bbox_of(planes):
    pts = [p for pl in planes for p in pl["p"]]
    if not pts:
        return None
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    zs = [p[2] for p in pts]
    return [min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)]


def overlaps(bb):
    return (
        bb[0] <= BOX["x"][1] and bb[3] >= BOX["x"][0]
        and bb[1] <= BOX["y"][1] and bb[4] >= BOX["y"][0]
        and bb[2] <= BOX["z"][1] and bb[5] >= BOX["z"][0]
    )


def main() -> int:
    raw = VMF_PATH.read_bytes()
    text = raw.decode("utf-8", errors="strict").replace("\r\n", "\n")
    lines = text.split("\n")
    blocks = parse_blocks(lines)

    solids = []
    entities = []
    for kind, start, end, anc in blocks:
        body = "\n".join(lines[start:end])
        if kind == "solid":
            planes = planes_of(body)
            bb = bbox_of(planes)
            if bb is None or not overlaps(bb):
                continue
            sid = None
            m = ID_RE.search(body)
            if m:
                sid = int(m.group(1))
            # 顶面（法线 z>0.9）
            tops = []
            for side_m in re.finditer(r"(?ms)^\s*side\n\s*\{\n(.*?)^\s*\}\n", body):
                sblk = side_m.group(1)
                pls = planes_of(sblk)
                if not pls or pls[0]["n"][2] <= 0.9:
                    continue
                mat = MAT_RE.search(sblk)
                tops.append({
                    "z": round(min(p[2] for p in pls[0]["p"]), 3),
                    "material": mat.group(1) if mat else None,
                })
            solids.append({
                "id": sid,
                "ancestors": anc,
                "bbox": [round(v, 2) for v in bb],
                "materials": sorted(set(MAT_RE.findall(body))),
                "sides": body.count("side\n"),
                "top_faces": tops,
                "has_displacement": "displacementinfo" in body,
            })
        elif kind == "entity":
            # 只记录 classname + origin 命中区域的实体
            kvs = dict(KV_RE.findall(body))
            origin = kvs.get("origin")
            if not origin:
                continue
            try:
                ox, oy, oz = [float(x) for x in origin.split()]
            except ValueError:
                continue
            if BOX["x"][0] <= ox <= BOX["x"][1] and BOX["y"][0] <= oy <= BOX["y"][1] and BOX["z"][0] <= oz <= BOX["z"][1]:
                entities.append({
                    "classname": kvs.get("classname"),
                    "targetname": kvs.get("targetname"),
                    "origin": [ox, oy, oz],
                    "model": kvs.get("model"),
                })

    solids.sort(key=lambda r: (r["bbox"][2], r["bbox"][1], r["bbox"][0]))
    result = {
        "vmf": str(VMF_PATH),
        "vmf_bytes": len(raw),
        "box": BOX,
        "candidate_solids": len(solids),
        "solids": solids,
        "entities": entities,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"candidate_solids={len(solids)} entities={len(entities)} out={OUT}")
    for r in solids:
        tops = ";".join(f"z{t['z']}/{t['material']}" for t in r["top_faces"]) or "-"
        print(f"id={r['id']} anc={'/'.join(r['ancestors'])} bbox={r['bbox']} top={tops}")
    for e in entities:
        print(f"ENT {e['classname']} tn={e['targetname']} origin={e['origin']} model={e['model']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
