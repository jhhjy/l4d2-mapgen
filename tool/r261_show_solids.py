# -*- coding: utf-8 -*-
"""R261：按 solid id 打印指定 brush 的包围盒、材质与面数。只读。"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_alone.vmf"
OUT = ROOT / "reports" / "r261_selected_brush_audit.json"
SOLID_RE = re.compile(r"(?ms)^\tsolid\n\t\{\n(.*?)^\t\}\n")
ID_RE = re.compile(r'^\t\t"id"\s+"(\d+)"', re.M)
SIDE_ID_RE = re.compile(r'^\t\t\t"id"\s+"(\d+)"', re.M)
PLANE_RE = re.compile(r'"plane"\s+"\(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\)"')
MAT_RE = re.compile(r'"material"\s+"([^"]+)"')


def bbox_of(block: str) -> list[float] | None:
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
    wanted = [int(x) for x in sys.argv[1:]] or [1, 622, 623, 756, 6163]
    text = VMF_PATH.read_text(encoding="utf-8")
    rows = []
    for m in SOLID_RE.finditer(text):
        block = m.group(1)
        id_m = ID_RE.search(block)
        if not id_m:
            continue
        sid = int(id_m.group(1))
        if sid not in wanted:
            continue
        bb = bbox_of(block)
        rows.append({
            "id": sid,
            "bbox": None if bb is None else [round(v, 2) for v in bb],
            "materials": sorted(set(MAT_RE.findall(block))),
            "sides": len(SIDE_ID_RE.findall(block)),
        })
    rows.sort(key=lambda r: r["id"])
    OUT.write_text(json.dumps({"vmf": str(VMF_PATH), "rows": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
    for r in rows:
        print(f"id={r['id']} bbox={r['bbox']} sides={r['sides']} mat={','.join(r['materials'])}")
    if len(rows) != len(wanted):
        print(f"missing={sorted(set(wanted) - {r['id'] for r in rows})}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
