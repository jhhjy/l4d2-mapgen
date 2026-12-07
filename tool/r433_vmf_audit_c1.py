# -*- coding: utf-8 -*-
"""R431：M3-01 样板 VMF 几何审计（只读）。

核对三件事：
1. 台面板 bbox 是否为 3 格宽 × 3 格长（768 × 768）、顶面 z=96；
2. 两端梯段各 8 级、每级深 28、单级升 12，合计 224 深、96 高；
3. 所有梯段/台面 bbox 是否完全落在中央大厅格子范围内（不插进走廊侧墙）。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "maze_c1.vmf"
OUT = ROOT / "reports" / "r433_maze_c1_deck_audit.json"

SOLID_RE = re.compile(r"(?ms)^\tsolid\n\t\{\n(.*?)^\t\}\n")
PLANE_RE = re.compile(
    r'"plane"\s+"\(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\)"'
)
MAT_RE = re.compile(r'"material"\s+"([^"]+)"')

# 由 route.json / 生成器常量推出的期望值（CELL=256, X0=Y0=0, mid=7）
CELL, MID = 256.0, 7
DECK = (5 * CELL, 6 * CELL, 8 * CELL, 9 * CELL)   # x0, y0, x1, y1 = 1280,1536,2048,2304（run=(6,5)->(6,9)，halfWidth=384）
HALL = ((MID - 2) * CELL, (MID - 2) * CELL, (MID + 3) * CELL, (MID + 3) * CELL)  # 1280..2560


def bbox_of(block: str):
    pts = []
    for m in PLANE_RE.finditer(block):
        v = [float(x) for x in m.groups()]
        pts.extend([(v[0], v[1], v[2]), (v[3], v[4], v[5]), (v[6], v[7], v[8])])
    if not pts:
        return None
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; zs = [p[2] for p in pts]
    return [min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)]


def main() -> None:
    text = VMF.read_text(encoding="utf-8", errors="replace")
    solids = []
    for m in SOLID_RE.finditer(text):
        bb = bbox_of(m.group(1))
        if not bb:
            continue
        mat = MAT_RE.search(m.group(1))
        solids.append({"bbox": bb, "mat": mat.group(1) if mat else ""})

    # 只看与台面/梯段区域相交的实体
    region = [DECK[0] - 8, DECK[1] - 320, -10, DECK[2] + 8, DECK[3] + 320, 140]

    def hit(s):
        b = s["bbox"]
        return not (b[3] < region[0] or b[0] > region[3] or
                    b[4] < region[1] or b[1] > region[4] or
                    b[5] < region[2] or b[2] > region[5])

    near = [s for s in solids if hit(s)]

    # 台面板：顶面 96、厚度 8、覆盖 DECK
    deck = [s for s in near
            if abs(s["bbox"][5] - 96) < 0.6 and abs(s["bbox"][4] - s["bbox"][1]) > 700]

    # 梯段：整宽 768、单块 28 深、顶面是 12 的倍数
    steps = []
    for s in near:
        b = s["bbox"]
        if abs((b[3] - b[0]) - 768) < 0.6 and abs((b[4] - b[1]) - 28) < 0.6:
            steps.append(s)

    outside = [s for s in steps + deck
               if s["bbox"][0] < HALL[0] - 0.6 or s["bbox"][1] < HALL[1] - 0.6 or
               s["bbox"][3] > HALL[2] + 0.6 or s["bbox"][4] > HALL[3] + 0.6]

    tops = sorted({round(s["bbox"][5], 3) for s in steps})
    res = {
        "vmf": str(VMF),
        "vmf_bytes": VMF.stat().st_size,
        "solids_total": len(solids),
        "near_region": len(near),
        "deck_slabs": [s["bbox"] for s in deck],
        "step_count": len(steps),
        "step_tops": tops,
        "step_y_ranges": sorted({(round(s["bbox"][1], 1), round(s["bbox"][4], 1)) for s in steps}),
        "outside_hall": [s["bbox"] for s in outside],
        "checks": {
            "deck_3x3": any(abs(s["bbox"][3] - s["bbox"][0] - 768) < 0.6 and
                            abs(s["bbox"][4] - s["bbox"][1] - 768) < 0.6 and
                            abs(s["bbox"][5] - 96) < 0.6 for s in deck),
            "steps_16_of_28": len(steps) == 16,
            "steps_inside_hall": len(outside) == 0,
            "step_rise_12": all(abs((t % 12)) < 0.01 for t in tops),
        },
    }
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(res["checks"], ensure_ascii=False))
    print("DECK=", res["deck_slabs"])
    print("STEPS=", res["step_count"], "TOPS=", tops)
    print("Y_RANGES=", res["step_y_ranges"])
    print("OUTSIDE=", len(outside))


if __name__ == "__main__":
    main()
