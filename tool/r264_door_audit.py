# -*- coding: utf-8 -*-
"""R264：审计 skyscraper_c2 检修口 z388/400/412 台阶与 BOT 卡点。

只读：解析 VMF 门洞附近实体/世界 brush，按 z 平面做 BSP 点阵；
不改 VMF/BSP/NAV，不启动游戏。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from srctools.bsp import BSP
from srctools.math import Vec

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "skyscraper_c2.vmf"
BSP_PATH = ROOT / "maps" / "campaign" / "skyscraper_c2.bsp"
OUT = ROOT / "reports" / "r264_door_audit.json"
REGION = (-3130.0, -360.0, 360.0, -3040.0, -200.0, 440.0)

PLANE_RE = re.compile(r'"plane"\s+"\(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\)"')
MAT_RE = re.compile(r'"material"\s+"([^"]+)"')
ENT_RE = re.compile(r"(?ms)^entity\r?\n\{(.*?)^\}")
KEY_RE = re.compile(r'^\s*"([^"]+)"\s+"([^"]*)"', re.M)


def bbox_of(block: str):
    """从 plane 三个点取轴对齐包围盒。"""
    pts = []
    for m in PLANE_RE.finditer(block):
        vals = [float(x) for x in m.groups()]
        pts.extend([(vals[0], vals[1], vals[2]), (vals[3], vals[4], vals[5]), (vals[6], vals[7], vals[8])])
    if not pts:
        return None
    return [min(p[0] for p in pts), min(p[1] for p in pts), min(p[2] for p in pts),
            max(p[0] for p in pts), max(p[1] for p in pts), max(p[2] for p in pts)]


def intersects(bb) -> bool:
    """判断 bbox 是否与门洞区域相交。"""
    return not (bb[3] < REGION[0] or bb[0] > REGION[3] or bb[4] < REGION[1]
                or bb[1] > REGION[4] or bb[5] < REGION[2] or bb[2] > REGION[5])


def main() -> int:
    """列出实体/世界 brush 并做 z 平面点阵。"""
    text = VMF.read_text(encoding="utf-8")
    rows = []
    for m in ENT_RE.finditer(text):
        body = m.group(1)
        keys = dict(KEY_RE.findall(body))
        if "classname" not in keys:
            continue
        for sm in re.finditer(r"(?ms)^solid\r?\n\{(.*?)^\s*\}", body):
            bb = bbox_of(sm.group(1))
            if bb is None or not intersects(bb):
                continue
            rows.append({
                "classname": keys["classname"],
                "targetname": keys.get("targetname", ""),
                "bbox": [round(v, 2) for v in bb],
                "materials": sorted(set(MAT_RE.findall(sm.group(1)))),
            })
    # world solids（顶层缩进 1 个 tab）
    for sm in re.finditer(r"(?ms)^\tsolid\r?\n\t\{(.*?)^\t\}", text):
        bb = bbox_of(sm.group(1))
        if bb is None or not intersects(bb):
            continue
        id_m = re.search(r'^\t\t"id"\s+"(\d+)"', sm.group(1), re.M)
        rows.append({
            "classname": "world",
            "targetname": "",
            "id": int(id_m.group(1)) if id_m else 0,
            "bbox": [round(v, 2) for v in bb],
            "materials": sorted(set(MAT_RE.findall(sm.group(1)))),
        })

    bsp = BSP(BSP_PATH)
    grids = {}
    for z in (388, 400, 412, 420):
        grid = []
        for y in range(-340, -199, 20):
            line = []
            for x in range(-3120, -3039, 20):
                hits = []
                for i, brush in enumerate(bsp.brushes):
                    if all(side.plane.normal.dot(Vec(x, y, z)) <= side.plane.dist + 0.1 for side in brush.sides):
                        mats = {str(s.texinfo._info.mat) for s in brush.sides}
                        if "TOOLS/TOOLSTRIGGER" in mats:
                            continue
                        hits.append(i)
                line.append({"x": x, "y": y, "brush": hits})
            grid.append(line)
        grids[f"z{z}"] = grid

    audit = {"region": REGION, "rows": rows, "grids": grids}
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"ROWS {len(rows)}")
    for r in rows:
        print(r["classname"], r.get("targetname", ""), r.get("id", ""), r["bbox"], r["materials"])
    for z, grid in grids.items():
        print("GRID", z)
        for line in grid:
            print(line[0]["y"], [(p["x"], p["brush"]) for p in line])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
