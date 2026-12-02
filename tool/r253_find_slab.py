# -*- coding: utf-8 -*-
"""R253：定位低区上方 z88-96 混凝土板所属实体，判断是否 func_detail/func_brush。"""
from __future__ import annotations

import json
from pathlib import Path

from srctools import vmf

VMF_PATH = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_alone.vmf")
OUT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r253_slab_owner.json")


def main() -> int:
    doc = vmf.VMF.parse(VMF_PATH)
    hits = []
    for brush in doc.brushes:
        mn, mx = brush.get_bbox()
        # 目标混凝土板：x 2048..2560 / y 1536..2304 / z 88..96
        if abs(mn.x - 2048) < 1 and abs(mx.x - 2560) < 1 and abs(mn.y - 1536) < 1 and abs(mx.y - 2304) < 1 and abs(mn.z - 88) < 1 and abs(mx.z - 96) < 1:
            parent = getattr(brush, "parent", None)
            ents = []
            if parent is not None:
                # func_detail 的父实体通常是 func_detail；world 则 parent 为 worldspawn。
                try:
                    ents = [dict(e.items()) for e in [parent]]
                except Exception:
                    ents = [{"repr": repr(parent)}]
            hits.append({
                "brush_id": str(getattr(brush, "id", "")),
                "first_side_id": str(getattr(brush.sides[0], "id", "")) if brush.sides else "",
                "parent": ents,
                "bbox": [round(v, 2) for v in (mn.x, mn.y, mn.z, mx.x, mx.y, mx.z)],
                "materials": sorted({str(side.mat) for side in brush.sides}),
            })
    OUT.write_text(json.dumps({"hits": hits}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"hits": hits}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
