# -*- coding: utf-8 -*-
"""R246：island_c2 地形三角面级审计（按 solid 分组）。

每个地形 solid 有 3 个侧壁 + 1 个顶面 + 1 个 NODRAW 底面；
排除 NODRAW 后，取法线 |Z| 最大的面作为顶面，避免把底面误判成顶面。
只读，不改 VMF/BSP。
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from collections import Counter
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "island_c2.vmf"
OUT = ROOT / "reports" / "r246_island_c2_faces.json"
WATER_Z = 8.0

ID_RE = re.compile(rb'"id" "(-?\d+)"')
PLANE_RE = re.compile(rb'"plane" "\(([^)]*)\) \(([^)]*)\) \(([^)]*)\)"')
MAT_RE = re.compile(rb'"material" "([^"]*)"')
SOLID_MARK = b"\tsolid\r\n\t{"
SIDE_MARK = b"\t\tside\r\n\t\t{"


def sha(data: bytes) -> str:
    """字节 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def entity_block(text: bytes, needle: bytes) -> tuple[int, int, bytes]:
    """找含 needle 的 entity 块，按括号配对。"""
    idx = text.find(needle)
    if idx < 0:
        raise ValueError(f"找不到 {needle!r}")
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


def blocks_with_marker(block: bytes, marker: bytes):
    """枚举指定 marker 的块，返回 (start, end, 内容不含外层花括号)。"""
    idx = 0
    while True:
        start = block.find(marker, idx)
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
            raise ValueError("块括号不闭合")
        yield start, end, block[brace + 1:end - 1]
        idx = end


def face_points(face: bytes) -> list[tuple[float, float, float]]:
    """读取面 plane 的三个点。"""
    m = PLANE_RE.search(face)
    if not m:
        return []
    pts = []
    for group in m.groups():
        nums = re.findall(rb"-?\d+(?:\.\d+)?", group)
        if len(nums) < 3:
            return []
        pts.append(tuple(float(v) for v in nums[:3]))
    return pts


def normal(pts: list[tuple[float, float, float]]) -> tuple[float, float, float]:
    """平面法线（前两点叉积）。"""
    ax, ay, az = pts[0]
    bx, by, bz = pts[1]
    cx, cy, cz = pts[2]
    ux, uy, uz = bx - ax, by - ay, bz - az
    vx, vy, vz = cx - ax, cy - ay, cz - az
    nx = uy * vz - uz * vy
    ny = uz * vx - ux * vz
    nz = ux * vy - uy * vx
    length = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
    return nx / length, ny / length, nz / length


def bbox(pts: list[tuple[float, float, float]]) -> dict:
    """顶点包围盒。"""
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
        "zmin": min(zs),
    }


def main() -> int:
    """分组取顶面，输出沙顶/草顶清单。"""
    data = VMF.read_bytes()
    _, _, shelf = entity_block(data, b'"classname" "func_detail"')
    tops = []
    all_face_materials = Counter()
    solids_count = 0
    for _, _, solid in blocks_with_marker(shelf, SOLID_MARK):
        solids_count += 1
        solid_m = ID_RE.search(solid)
        solid_id = int(solid_m.group(1)) if solid_m else None
        candidates = []
        for _, _, face in blocks_with_marker(solid, SIDE_MARK):
            mat_m = MAT_RE.search(face)
            pts = face_points(face)
            if not mat_m or not pts:
                continue
            mat = mat_m.group(1).decode("utf-8", "replace")
            all_face_materials[mat] += 1
            if mat.upper().startswith("TOOLS/TOOLSNODRAW"):
                continue
            n = normal(pts)
            bb = bbox(pts)
            candidates.append({
                "side_id": (lambda m: int(m.group(1)) if m else None)(ID_RE.search(face)),
                "material": mat,
                "normal": [round(v, 4) for v in n],
                **bb,
            })
        if not candidates:
            continue
        # 顶面在非 NODRAW 面中 |nz| 最大；底面已排除，侧壁 nz 接近 0。
        top = max(candidates, key=lambda f: abs(f["normal"][2]))
        top["solid_id"] = solid_id
        top["face_count"] = len(candidates) + 1
        tops.append(top)

    sand_tops = [f for f in tops if f["material"] == "coord2map/island_sand"]
    grass_tops = [f for f in tops if f["material"] == "coord2map/island_grass"]
    other_tops = [f for f in tops if f["material"] not in ("coord2map/island_sand", "coord2map/island_grass")]
    buckets = Counter()
    for f in sand_tops:
        z = f["zmax"]
        if z <= 16:
            buckets["<=16"] += 1
        elif z <= 32:
            buckets["16-32"] += 1
        elif z <= 64:
            buckets["32-64"] += 1
        elif z <= 128:
            buckets["64-128"] += 1
        else:
            buckets[">128"] += 1

    out = {
        "round": "R246",
        "map": "island_c2",
        "audit_only": True,
        "vmf": {"bytes": len(data), "sha256": sha(data)},
        "water_top_z": WATER_Z,
        "func_detail": {"id": 7501, "solids": solids_count},
        "face_material_counts": dict(all_face_materials.most_common()),
        "top_faces": {
            "total": len(tops),
            "sand": len(sand_tops),
            "grass": len(grass_tops),
            "other": len(other_tops),
            "sand_zmax_buckets": dict(buckets),
        },
        "sand_top_faces": sorted(sand_tops, key=lambda f: f["zmin"]),
        "sand_top_zmin_min": min((f["zmin"] for f in sand_tops), default=None),
        "sand_top_zmin_max": max((f["zmin"] for f in sand_tops), default=None),
        "sand_top_zmax_min": min((f["zmax"] for f in sand_tops), default=None),
        "sand_top_zmax_max": max((f["zmax"] for f in sand_tops), default=None),
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "sand_top_faces"}, ensure_ascii=False, indent=2))
    for f in sorted(sand_tops, key=lambda x: x["zmin"]):
        print(
            f"SOLID {f['solid_id']} SIDE {f['side_id']} zmin={f['zmin']:.1f} zmax={f['zmax']:.1f} "
            f"cx={f['cx']:.1f} cy={f['cy']:.1f} nz={f['normal'][2]:.2f}"
        )
    print(f"WROTE {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
