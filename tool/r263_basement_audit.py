# -*- coding: utf-8 -*-
"""R263：审计低区北侧 y1650..2400 与 z96 平台，寻找可行走入口。

只读 VMF/BSP：列出该范围内世界 brush，并在 z1/z96 两个高度做
点阵碰撞测试，不改任何地图文件。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from srctools.bsp import BSP
from srctools.math import Vec

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "maze_alone.vmf"
BSP_PATH = ROOT / "maps" / "maze_alone.bsp"
OUT = ROOT / "reports" / "r263_basement_audit.json"
REGION = (2000.0, 1650.0, -10.0, 2600.0, 2400.0, 320.0)

SOLID_RE = re.compile(r"(?ms)^\tsolid\n\t\{\n(.*?)^\t\}\n")
SOLID_ID_RE = re.compile(r'^\t\t"id"\s+"(\d+)"', re.M)
PLANE_RE = re.compile(r'"plane"\s+"\(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\)"')
MAT_RE = re.compile(r'"material"\s+"([^"]+)"')


def bbox_of(block: str):
    """从所有 plane 的三点取轴对齐包围盒。"""
    pts = []
    for m in PLANE_RE.finditer(block):
        vals = [float(x) for x in m.groups()]
        pts.extend([(vals[0], vals[1], vals[2]), (vals[3], vals[4], vals[5]), (vals[6], vals[7], vals[8])])
    if not pts:
        return None
    return [min(p[0] for p in pts), min(p[1] for p in pts), min(p[2] for p in pts),
            max(p[0] for p in pts), max(p[1] for p in pts), max(p[2] for p in pts)]


def intersects(bb) -> bool:
    """判断 bbox 是否与审计区域相交。"""
    return not (bb[3] < REGION[0] or bb[0] > REGION[3] or bb[4] < REGION[1]
                or bb[1] > REGION[4] or bb[5] < REGION[2] or bb[2] > REGION[5])


def main() -> int:
    """列出 brush 并做 z1/z96 点阵。"""
    text = VMF.read_text(encoding="utf-8")
    rows = []
    for m in SOLID_RE.finditer(text):
        id_m = SOLID_ID_RE.search(m.group(1))
        bb = bbox_of(m.group(1))
        if not id_m or bb is None or not intersects(bb):
            continue
        rows.append({
            "id": int(id_m.group(1)),
            "bbox": [round(v, 2) for v in bb],
            "materials": sorted(set(MAT_RE.findall(m.group(1)))),
            "sides": len(re.findall(r"^\t\t\tside$", m.group(1), re.M)),
        })

    bsp = BSP(BSP_PATH)
    grids = {}
    for z in (1, 96):
        grid = []
        for y in range(1680, 2321, 40):
            line = []
            for x in range(2180, 2561, 40):
                hit = None
                for i, brush in enumerate(bsp.brushes):
                    if all(side.plane.normal.dot(Vec(x, y, z)) <= side.plane.dist + 0.1 for side in brush.sides):
                        hit = i
                        break
                line.append({"x": x, "y": y, "brush": hit})
            grid.append(line)
        grids[f"z{z}"] = grid

    audit = {"region": REGION, "brush_count": len(rows), "brushes": rows, "grids": grids}
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"BRUSHES {len(rows)}")
    for row in rows:
        print(row["id"], row["bbox"], row["materials"], row["sides"])
    for z, grid in grids.items():
        print("GRID", z)
        for line in grid:
            print(line[0]["y"], [(p["x"], p["brush"]) for p in line])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
