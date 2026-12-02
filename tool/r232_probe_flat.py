# -*- coding: utf-8 -*-
"""R232 第六探针：island_c2 台地西缘找平缓沙面。

50 步网格；要求 40 单位内高差 <=8、离最近道具 >=60、地面 z>=900，
并按“到西侧跌落线距离”排序，供贴地救生圈选点。
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))

from r92_island_c3_groundfix import floor_at  # noqa: E402
from srctools import Vec  # noqa: E402
from srctools.bsp import BSP  # noqa: E402

BSP_PATH = ROOT / "maps" / "campaign" / "island_c2.bsp"
OUT = ROOT / "reports" / "r232_probe_flat.json"
SPAWN = Vec(-2318.26, -2374.84, 1237.86)


def main() -> None:
    """打印平整候选。"""
    bsp = BSP(str(BSP_PATH))
    props = [(str(p.model).split("#")[0], Vec(p.origin)) for p in bsp.props]
    cands = []
    for ix in range(-58, -45):
        for iy in range(-56, -37):
            x, y = ix * 50, iy * 50
            h = floor_at(bsp, x, y, 1500, 700)
            if not h:
                continue
            z, mat = h[0], h[1]
            if z < 900:
                continue
            zs = []
            for dx, dy in ((40, 0), (-40, 0), (0, 40), (0, -40), (28, 28), (-28, -28)):
                h2 = floor_at(bsp, x + dx, y + dy, z + 80, 600)
                if not h2:
                    zs = []
                    break
                zs.append(h2[0])
            if not zs:
                continue
            relief = max(zs + [z]) - min(zs + [z])
            if relief > 8:
                continue
            near = min((math.hypot(p[1].x - x, p[1].y - y), p[0]) for p in props)
            if near[0] < 60:
                continue
            # 西侧跌落：x-150 处高度
            west = floor_at(bsp, x - 150, y, z + 60, 600)
            drop = round(z - west[0], 1) if west else None
            cands.append({
                "x": x, "y": y, "z": round(z, 1), "mat": mat, "relief": round(relief, 1),
                "near_d": round(near[0], 1), "near_m": near[1],
                "west_drop150": drop,
                "dspawn": round(math.hypot(x - SPAWN.x, y - SPAWN.y), 0),
            })
    print(f"FLAT_CANDS={len(cands)}")
    for r in sorted(cands, key=lambda r: (-(r["west_drop150"] or -999), r["dspawn"]))[:30]:
        print(f"x={r['x']:6d} y={r['y']:6d} z={r['z']:7.1f} {r['mat']:22s} relief={r['relief']:5.1f} "
              f"clear={r['near_d']:6.1f}({r['near_m']}) westDrop={r['west_drop150']} d={r['dspawn']:4.0f}")
    OUT.write_text(json.dumps(cands, ensure_ascii=False, indent=1), encoding="utf-8")
    print("WROTE", OUT)


if __name__ == "__main__":
    main()
