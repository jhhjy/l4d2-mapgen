# -*- coding: utf-8 -*-
"""R241：maze_alone 走道/楼梯结构材质只读盘点。

只读 VMF，不写回、不编译。
"""
from __future__ import annotations

import json
from pathlib import Path
from collections import Counter
from srctools import vmf

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAP = ROOT / "maps" / "maze_alone.vmf"
OUT = ROOT / "reports" / "r241_maze_alone_material_probe.json"

# R222/R224 结构大致范围：x 2080..2190，y 1500..2060，z 0..300。
REGION = (2060.0, 1480.0, -10.0, 2200.0, 2080.0, 320.0)


def in_region(bb) -> bool:
    """判断刷子包围盒是否完全落在走道结构区域。"""
    mn, mx = bb
    return (REGION[0] <= mn.x and REGION[1] <= mn.y and REGION[2] <= mn.z
            and mx.x <= REGION[3] and mx.y <= REGION[4] and mx.z <= REGION[5])


def main() -> int:
    doc = vmf.VMF.parse(MAP)
    rows = []
    counts = Counter()
    for brush in doc.brushes:
        mats = sorted({str(side.mat) for side in brush.sides})
        bb = brush.get_bbox()
        if not in_region(bb):
            continue
        rows.append({
            "id": brush.id,
            "bbox": [round(v, 2) for v in (bb[0].x, bb[0].y, bb[0].z, bb[1].x, bb[1].y, bb[1].z)],
            "materials": mats,
        })
        for mat in mats:
            counts[mat] += 1

    # 全图 metalwall003a / ironmetal01 的总量，判断是否有别的墙也用同材质。
    global_counts = Counter()
    for brush in doc.brushes:
        for mat in {str(side.mat) for side in brush.sides}:
            if mat in {"metal/metalwall003a", "metal/ironmetal01"}:
                global_counts[mat] += 1

    result = {
        "map": "maze_alone",
        "vmf": str(MAP),
        "brush_count": len(doc.brushes),
        "entity_count": len(doc.entities),
        "region": REGION,
        "region_brush_count": len(rows),
        "region_material_counts": dict(counts),
        "global_material_counts": dict(global_counts),
        "region_brushes": rows,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"brushes={len(doc.brushes)} ents={len(doc.entities)} region={len(rows)}")
    print("region materials:", dict(counts))
    print("global:", dict(global_counts))
    for r in rows:
        print(r)
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
