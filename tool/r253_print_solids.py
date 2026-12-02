# -*- coding: utf-8 -*-
"""R253：打印 solid 608 / 624 的实体归属、六面 plane 与 bbox，准备开楼梯井。"""
from __future__ import annotations

import json
from pathlib import Path

from srctools import vmf

VMF_PATH = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_alone.vmf")
OUT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r253_slab_platform_solids.json")


def main() -> int:
    doc = vmf.VMF.parse(VMF_PATH)
    hits = []
    for brush in doc.brushes:
        if str(getattr(brush, "id", "")) not in {"608", "624"}:
            continue
        mn, mx = brush.get_bbox()
        hits.append({
            "id": str(getattr(brush, "id", "")),
            "parent": repr(getattr(brush, "parent", None)),
            "bbox": [round(v, 2) for v in (mn.x, mn.y, mn.z, mx.x, mx.y, mx.z)],
            "sides": [
                {"id": str(side.id), "plane": str(side.plane), "mat": str(side.mat)}
                for side in brush.sides
            ],
        })
    OUT.write_text(json.dumps({"hits": hits}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"hits": hits}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
