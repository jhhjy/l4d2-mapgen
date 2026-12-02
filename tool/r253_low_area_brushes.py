# -*- coding: utf-8 -*-
"""R253：只读盘点低区 (2275,1575,0) 与楼梯之间的实体 brush，找墙/台阶/开口。"""
from __future__ import annotations

import json
from pathlib import Path

from srctools import vmf

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_alone.vmf"
OUT = ROOT / "reports" / "r253_low_area_brushes.json"

# 低区周边查询盒：覆盖楼梯东侧、低区南/北/东三个方向。
BOX = (2140.0, 1450.0, -16.0, 2350.0, 1720.0, 120.0)


def main() -> int:
    doc = vmf.VMF.parse(VMF_PATH)
    out = []
    for brush in doc.brushes:
        mn, mx = brush.get_bbox()
        # 只保留与查询盒相交的 brush，不要求完全包含。
        if mx.x < BOX[0] or mn.x > BOX[3] or mx.y < BOX[1] or mn.y > BOX[4] or mx.z < BOX[2] or mn.z > BOX[5]:
            continue
        out.append({
            "id": brush.id,
            "bbox": [round(v, 2) for v in (mn.x, mn.y, mn.z, mx.x, mx.y, mx.z)],
            "materials": sorted({str(side.mat) for side in brush.sides}),
        })

    # 按 x 起点排序，便于看出低区东/西两侧是否有连续墙。
    out.sort(key=lambda r: (r["bbox"][0], r["bbox"][1], r["bbox"][2]))
    result = {
        "vmf": str(VMF_PATH),
        "box": BOX,
        "count": len(out),
        "brushes": out,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"count": len(out), "brushes": out}, ensure_ascii=False, indent=2))
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
