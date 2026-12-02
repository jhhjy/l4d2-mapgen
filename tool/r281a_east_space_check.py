# -*- coding: utf-8 -*-
"""R281 步骤二：加宽前的空间净空检查（只看 x 东侧有没有障碍）。

把楔体从 x2174 加宽到 2206，必然占用 x2174–2206 这段空间。先只读列出
该区所有世界刷与实体刷的包围盒，确认没有墙/柱/栏杆挡在那里。
另外统计阶梯护栏总数，避免漏改导致栏杆留在坡道中间。
"""
from __future__ import annotations

import json
from pathlib import Path

from srctools.vmf import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_alone.vmf"
OUT = ROOT / "reports" / "r281_east_space.json"

# 新增空间：x2174..2206，坡道 y1528..1810，顶台 y1792..2048，z 到 252。
NEWBOX = (2170.0, 2212.0, 1500.0, 2060.0, -16.0, 300.0)
# 阶梯护栏识别：x 跨 2172..2178（宽 6），y 跨度 8 或 22，z 跨 72 或 4。
RAIL_X = (2172.0, 2178.0)


def main() -> int:
    """列出新增空间内的所有刷，并统计 x2172–2178 的护栏数量。"""
    vmf = VMF.parse(str(VMF_PATH))
    x0, x1, y0, y1, z0, z1 = NEWBOX

    hits = []
    for solid in vmf.brushes:
        try:
            mn, mx = solid.get_bbox()
        except Exception:
            continue
        if mx.x < x0 or mn.x > x1 or mx.y < y0 or mn.y > y1 or mx.z < z0 or mn.z > z1:
            continue
        mats = {}
        try:
            for side in solid.sides:
                mats[side.material] = mats.get(side.material, 0) + 1
        except Exception:
            mats = {}
        hits.append({
            "id": solid.id,
            "min": [round(mn.x, 1), round(mn.y, 1), round(mn.z, 1)],
            "max": [round(mx.x, 1), round(mx.y, 1), round(mx.z, 1)],
            "materials": sorted(mats),
        })

    hits.sort(key=lambda r: (r["min"][2], r["min"][1], r["min"][0]))

    # 栏统计：x 正好 2172..2178 的世界刷
    rails = []
    for solid in vmf.brushes:
        try:
            mn, mx = solid.get_bbox()
        except Exception:
            continue
        if abs(mn.x - RAIL_X[0]) < 0.5 and abs(mx.x - RAIL_X[1]) < 0.5:
            rails.append({
                "id": solid.id,
                "min": [round(mn.y, 1), round(mn.z, 1)],
                "max": [round(mx.y, 1), round(mx.z, 1)],
            })
    rails.sort(key=lambda r: r["min"][1])

    payload = {
        "round": "R281",
        "newbox": NEWBOX,
        "east_space_hits": len(hits),
        "east_space": hits,
        "rail_x1980_count": len(rails),
        "rails": rails,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"EAST_SPACE_HITS={len(hits)}")
    for r in hits:
        print(f"  id={r['id']:>5} {r['min']} -> {r['max']} {','.join(r['materials'])}")
    print(f"RAIL_COUNT={len(rails)}")
    for r in rails:
        print(f"  id={r['id']:>5} y{r['min'][0]}..{r['max'][0]} z{r['min'][1]}..{r['max'][1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
