# -*- coding: utf-8 -*-
"""R166：从 VMF 找出生点附近道路刷子，给出可站的边界参考。"""
from __future__ import annotations

import json
import math
from pathlib import Path

from srctools.vmf import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "campaign" / "wheat_c2.vmf"
OUT = ROOT / "reports" / "r166_wheat_road_boxes.json"
SPAWN = (6200.0, 6200.0, 551.0)


def main() -> None:
    """输出道路刷子包围盒和到出生点的距离。"""
    vmf = VMF.parse(VMF_PATH)
    rows = []
    for idx, brush in enumerate(vmf.brushes):
        if not any(side.mat.lower() == "coord2map/wheat_road" for side in brush.sides):
            continue
        mn, mx = brush.get_bbox()
        cx, cy = (mn.x + mx.x) / 2, (mn.y + mx.y) / 2
        dist = math.hypot(cx - SPAWN[0], cy - SPAWN[1])
        if dist > 1400:
            continue
        rows.append({
            "brush_index": idx,
            "bbox": [round(mn.x, 2), round(mn.y, 2), round(mn.z, 2),
                     round(mx.x, 2), round(mx.y, 2), round(mx.z, 2)],
            "center": [round(cx, 2), round(cy, 2), round((mn.z + mx.z) / 2, 2)],
            "distance_to_spawn": round(dist, 2),
        })
    rows.sort(key=lambda r: r["distance_to_spawn"])
    result = {"spawn": SPAWN, "road_boxes": rows}
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
