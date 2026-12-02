# -*- coding: utf-8 -*-
"""R261：只读解析 maze_alone 楼梯附近 brush，输出 bbox/材质/ID。

用途：在设计新的连续导步坡前，确认 12 级钢梯的世界 brush 编号和实际碰撞范围。
不修改 VMF/BSP/NAV；不调用 srctools 导出。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_alone.vmf"
OUT = ROOT / "reports" / "r261_maze_stairs_brush_audit.json"

SOLID_RE = re.compile(r"(?ms)^\tsolid\n\t\{\n(.*?)^\t\}\n")
ID_RE = re.compile(r'^\t\t"id"\s+"(\d+)"', re.M)
PLANE_RE = re.compile(r'"plane"\s+"\(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\)"')
MAT_RE = re.compile(r'"material"\s+"([^"]+)"')


def bbox_of(block: str) -> list[float] | None:
    """从所有 plane 的三个点取轴对齐包围盒。"""
    pts = []
    for m in PLANE_RE.finditer(block):
        vals = [float(x) for x in m.groups()]
        pts.extend([(vals[0], vals[1], vals[2]), (vals[3], vals[4], vals[5]), (vals[6], vals[7], vals[8])])
    if not pts:
        return None
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    zs = [p[2] for p in pts]
    return [min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)]


def main() -> int:
    text = VMF_PATH.read_text(encoding="utf-8")
    rows = []
    for m in SOLID_RE.finditer(text):
        block = m.group(1)
        id_m = ID_RE.search(block)
        if not id_m:
            continue
        sid = int(id_m.group(1))
        bb = bbox_of(block)
        if bb is None:
            continue
        mats = sorted(set(MAT_RE.findall(block)))
        # 只保留楼梯井/走道附近，避免输出整图
        if bb[0] >= 1950 and bb[3] <= 2350 and bb[1] >= 1400 and bb[4] <= 2150 and bb[2] <= 260:
            rows.append({
                "id": sid,
                "bbox": [round(v, 2) for v in bb],
                "materials": mats,
                "sides": block.count("\t\tside\n"),
            })
    rows.sort(key=lambda r: (r["bbox"][2], r["bbox"][1], r["bbox"][0]))

    # 点查询：用 bbox 近似判断某个位置是否被世界 brush 占据。
    # 这些点用于确认楼梯南侧低区是否有打通坡道入口的空间。
    probes = [
        (2142, 1470, 0), (2142, 1470, 10), (2142, 1490, 0),
        (2142, 1500, 0), (2142, 1504, 0), (2142, 1510, 0),
        (2142, 1520, 0), (2142, 1528, 0), (2142, 1530, 0),
        (2142, 1536, 0), (2142, 1550, 0), (2142, 1600, 0),
        (2180, 1600, 0), (2275, 1575, 0),
    ]
    all_rows = []
    for m in SOLID_RE.finditer(text):
        block = m.group(1)
        id_m = ID_RE.search(block)
        if not id_m:
            continue
        bb = bbox_of(block)
        if bb is None:
            continue
        all_rows.append({"id": int(id_m.group(1)), "bbox": bb, "materials": sorted(set(MAT_RE.findall(block)))})
    probe_results = []
    for p in probes:
        hit = [
            {"id": r["id"], "bbox": [round(v, 2) for v in r["bbox"]], "materials": r["materials"]}
            for r in all_rows
            if r["bbox"][0] <= p[0] <= r["bbox"][3]
            and r["bbox"][1] <= p[1] <= r["bbox"][4]
            and r["bbox"][2] <= p[2] <= r["bbox"][5]
        ]
        probe_results.append({"point": list(p), "brush_hits": hit})

    result = {
        "vmf": str(VMF_PATH),
        "vmf_bytes": VMF_PATH.stat().st_size,
        "candidate_solids": len(rows),
        "rows": rows,
        "probe_results": probe_results,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"candidate_solids={len(rows)} out={OUT}")
    for r in rows:
        print(f"id={r['id']:5d} bbox={r['bbox']} mat={','.join(r['materials'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
