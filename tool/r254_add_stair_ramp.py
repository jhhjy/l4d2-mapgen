# -*- coding: utf-8 -*-
"""R254：在钢梯踏步上方加一条不可见 toolsclip 导步坡。

目的：Source 自动 nav_generate 对 22 深/15 高的窄踏步丢弃了 1-12 级 nav 面，
只保留顶部第 12 级；用一条连续 36° 的 clip 坡面把楼梯井地坪接到 z192 走道，
玩家视觉仍是钢梯踏步，BOT 走连续可走面。只改 VMF，不改正式 BSP/NAV。
"""
from __future__ import annotations

import json
import shutil
from datetime import datetime
from pathlib import Path

from srctools import vmf
from srctools.math import Vec

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_alone.vmf"
OUT = ROOT / "reports" / "r254_stair_ramp.json"

# 钢梯踏步范围 x2110..2174；坡面从第一级前缘 y1528/z0 到走道前缘 y1792/z192。
X0, X1 = 2110.0, 2174.0
Y0, Y1 = 1528.0, 1792.0
Z0, Z1 = 0.0, 192.0
THICK = 2.0


def main() -> int:
    started = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(rf"D:\L4D2_Work\r254_stair_ramp_{started}")
    backup.mkdir(parents=True, exist_ok=True)
    shutil.copy2(VMF_PATH, backup / "maze_alone_pre_ramp.vmf")

    doc = vmf.VMF.parse(VMF_PATH)
    max_solid = max((s.id for s in doc.brushes), default=0)
    max_side = max((side.id for s in doc.brushes for side in s.sides), default=0)
    new_id = max_solid + 10
    side_base = max_side + 10

    # 6 个平面：上/下为顺坡面，四周为竖直侧面；上表面沿踏步前缘线。
    top_normal = Vec(0, -(Z1 - Z0), (Y1 - Y0)).norm()
    bottom_normal = -top_normal
    planes = [
        ((X0, Y0, Z0), top_normal),          # 上表面
        ((X0, Y0, Z0 - THICK), bottom_normal),  # 下表面
        ((X0, Y0, Z0), Vec(-1, 0, 0)),       # 西侧
        ((X1, Y0, Z0), Vec(1, 0, 0)),        # 东侧
        ((X0, Y0, Z0), Vec(0, -1, 0)),       # 南端
        ((X0, Y1, Z1), Vec(0, 1, 0)),        # 北端
    ]
    sides = []
    for i, (pos, normal) in enumerate(planes):
        side = vmf.Side.from_plane(doc, Vec(pos), normal, material="tools/toolsclip")
        side.id = side_base + i
        sides.append(side)

    solid = vmf.Solid(doc, id=new_id, sides=sides)
    doc.brushes.append(solid)
    with VMF_PATH.open("w", encoding="utf-8") as f:
        doc.export(f)

    # 只读校验：solid 数量 +1，坡面 bbox 覆盖踏步，且不重复 solid id。
    check = vmf.VMF.parse(VMF_PATH)
    ids = [s.id for s in check.brushes]
    ramp = next((s for s in check.brushes if s.id == new_id), None)
    result = {
        "vmf": str(VMF_PATH),
        "backup": str(backup),
        "solids_before": len(doc.brushes) - 1,
        "solids_after": len(check.brushes),
        "new_solid": new_id,
        "duplicate_ids": sorted({x for x in ids if ids.count(x) > 1}),
        "ramp_bbox": [] if ramp is None else [
            round(ramp.get_bbox()[0].x, 1), round(ramp.get_bbox()[0].y, 1), round(ramp.get_bbox()[0].z, 1),
            round(ramp.get_bbox()[1].x, 1), round(ramp.get_bbox()[1].y, 1), round(ramp.get_bbox()[1].z, 1),
        ],
        "ramp_materials": [] if ramp is None else sorted({str(s.mat) for s in ramp.sides}),
        "vmf_bytes": VMF_PATH.stat().st_size,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if ramp is not None and not result["duplicate_ids"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
