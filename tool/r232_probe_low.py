# -*- coding: utf-8 -*-
"""R232 第四探针：island_c2 低层岸线（z -50..400）扫描。

只读；600 步长找 50..320 的可站地面，判断是否真有海岸沙滩。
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
OUT = ROOT / "reports" / "r232_probe_low.json"


def main() -> None:
    """扫描低层地面。"""
    bsp = BSP(str(BSP_PATH))
    props = [(str(p.model).split("#")[0], Vec(p.origin)) for p in bsp.props]
    hits = []
    for ix in range(-11, 12):
        for iy in range(-11, 12):
            x, y = ix * 600, iy * 600
            h = floor_at(bsp, x, y, 400, -50)
            if not h:
                continue
            z, mat = round(h[0], 1), h[1]
            if z < 40 or z > 330:
                continue
            near = min((math.hypot(p[1].x - x, p[1].y - y), p[0]) for p in props)
            hits.append({"x": x, "y": y, "z": z, "mat": mat,
                         "near_d": round(near[0], 1), "near_m": near[1]})
    print(f"LOW_HITS={len(hits)}")
    for r in sorted(hits, key=lambda r: -r["near_d"])[:40]:
        print(f"x={r['x']:6d} y={r['y']:6d} z={r['z']:7.1f} {r['mat']:26s} clear={r['near_d']:7.1f} {r['near_m']}")
    mats = sorted({r["mat"] for r in hits})
    print("MATS=", mats)
    OUT.write_text(json.dumps(hits, ensure_ascii=False, indent=1), encoding="utf-8")
    print("WROTE", OUT)


if __name__ == "__main__":
    main()
