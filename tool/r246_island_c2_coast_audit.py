# -*- coding: utf-8 -*-
"""R246：island_c2 岸线材质只读审计。

目标：找出 func_detail 7501 内所有 island_sand 刷体，以及它们与水线 z=8 的高差，
判断哪些刷体适合做“湿沙过渡带”。本脚本只读，不改 VMF/BSP。
"""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "island_c2.vmf"
OUT = ROOT / "reports" / "r246_island_c2_coast_audit.json"
WATER_Z = 8.0

PLANE_RE = re.compile(rb'"plane" "\(([^)]*)\) \(([^)]*)\) \(([^)]*)\)"')
ID_RE = re.compile(rb'"id" "(-?\d+)"')
MAT_RE = re.compile(rb'"material" "([^"]*)"')


def sha(data: bytes) -> str:
    """字节 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def entity_block(text: bytes, classname: bytes) -> tuple[int, int, bytes]:
    """按 classname 找 entity 块并按花括号配对。"""
    idx = text.find(b'"classname" "' + classname + b'"')
    if idx < 0:
        raise ValueError(f"找不到 {classname!r}")
    start = text.rfind(b"entity", 0, idx)
    depth = 0
    for pos in range(start, len(text)):
        if text[pos:pos + 1] == b"{":
            depth += 1
        elif text[pos:pos + 1] == b"}":
            depth -= 1
            if depth == 0:
                return start, pos + 1, text[start:pos + 1]
    raise ValueError("实体括号不闭合")


def solid_blocks(block: bytes):
    """枚举实体内的 solid 块，返回 (start, end, block)。"""
    idx = 0
    while True:
        start = block.find(b"\tsolid\r\n\t{", idx)
        if start < 0:
            start = block.find(b"\tsolid\n\t{", idx)
        if start < 0:
            break
        brace = block.find(b"{", start)
        depth = 0
        end = -1
        for pos in range(brace, len(block)):
            if block[pos:pos + 1] == b"{":
                depth += 1
            elif block[pos:pos + 1] == b"}":
                depth -= 1
                if depth == 0:
                    end = pos + 1
                    break
        if end < 0:
            raise ValueError("solid 括号不闭合")
        yield start, end, block[start:end]
        idx = end


def parse_points(solid: bytes) -> list[tuple[float, float, float]]:
    """取刷体所有 plane 点。"""
    pts = []
    for m in PLANE_RE.finditer(solid):
        for group in m.groups():
            nums = re.findall(rb"-?\d+(?:\.\d+)?", group)
            if len(nums) >= 3:
                pts.append(tuple(float(v) for v in nums[:3]))
    return pts


def bbox(pts: list[tuple[float, float, float]]) -> dict:
    """点集包围盒。"""
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    zs = [p[2] for p in pts]
    return {
        "x": [min(xs), max(xs)],
        "y": [min(ys), max(ys)],
        "z": [min(zs), max(zs)],
        "cx": (min(xs) + max(xs)) / 2.0,
        "cy": (min(ys) + max(ys)) / 2.0,
        "zmax": max(zs),
    }


def main() -> int:
    """审计 sand 刷体分布并输出 JSON。"""
    data = VMF.read_bytes()
    f_start, f_end, shelf = entity_block(data, b"func_detail")
    brushes = []
    materials_all = Counter()
    for start, end, solid in solid_blocks(shelf):
        id_m = ID_RE.search(solid)
        if not id_m:
            continue
        bid = int(id_m.group(1))
        mats = [m.group(1).decode("utf-8", "replace") for m in MAT_RE.finditer(solid)]
        for mat in mats:
            materials_all[mat] += 1
        pts = parse_points(solid)
        if not pts:
            continue
        bb = bbox(pts)
        brushes.append({
            "id": bid,
            "materials": mats,
            "faces": len(MAT_RE.findall(solid)),
            "planes": len(PLANE_RE.findall(solid)),
            **bb,
        })

    sand = [b for b in brushes if any("island_sand" in m for m in b["materials"])]
    grass = [b for b in brushes if any("island_grass" in m for m in b["materials"])]
    sand_near = [b for b in sand if b["zmax"] <= WATER_Z + 20.0]
    sand_low = [b for b in sand if b["zmax"] <= WATER_Z + 40.0]
    sand_mid = [b for b in sand if WATER_Z + 40.0 < b["zmax"] <= WATER_Z + 80.0]

    z_ranges = defaultdict(int)
    for b in sand:
        zmax = b["zmax"]
        if zmax <= 16:
            k = "<=16"
        elif zmax <= 28:
            k = "16-28"
        elif zmax <= 48:
            k = "28-48"
        elif zmax <= 88:
            k = "48-88"
        else:
            k = ">88"
        z_ranges[k] += 1

    out = {
        "round": "R246",
        "map": "island_c2",
        "audit_only": True,
        "vmf": {"bytes": len(data), "sha256": sha(data)},
        "func_detail": {"id": 7501, "solids": len(brushes), "materials_total": dict(materials_all.most_common(20))},
        "water_top_z": WATER_Z,
        "sand": {
            "brush_count": len(sand),
            "face_count": sum(b["faces"] for b in sand),
            "zmax_distribution": dict(z_ranges),
            "le_28_count": len(sand_near),
            "le_48_count": len(sand_low),
            "48_to_88_count": len(sand_mid),
        },
        "grass": {"brush_count": len(grass), "face_count": sum(b["faces"] for b in grass)},
        "sand_brushes": sand,
        "sand_le_28_ids": [b["id"] for b in sand_near],
        "sand_le_48_ids": [b["id"] for b in sand_low],
        "sand_48_to_88_ids": [b["id"] for b in sand_mid],
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "sand_brushes"}, ensure_ascii=False, indent=2))
    print(f"WROTE {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
