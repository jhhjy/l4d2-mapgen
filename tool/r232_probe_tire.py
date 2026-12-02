# -*- coding: utf-8 -*-
"""R232 第七探针：胎堆周边落点扫描。

以 tirestack3 (-2347.9,-1710.8) 为圆心，半径 60..130 找平地；
要求 30 单位内高差 <=4、离其他道具 >=40，输出材质与高度。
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
OUT = ROOT / "reports" / "r232_probe_tire.json"
STACK = Vec(-2347.9, -1710.8, 1205.2)


def main() -> None:
    """打印胎堆周边候选点。"""
    bsp = BSP(str(BSP_PATH))
    props = [(str(p.model).split("#")[0], Vec(p.origin)) for p in bsp.props]
    out = []
    for r in (60, 75, 90, 105, 120, 135):
        for deg in range(0, 360, 15):
            x = STACK.x + r * math.cos(math.radians(deg))
            y = STACK.y + r * math.sin(math.radians(deg))
            h = floor_at(bsp, x, y, 1400, 900)
            if not h:
                continue
            z, mat = h[0], h[1]
            zs = [z]
            for dx, dy in ((30, 0), (-30, 0), (0, 30), (0, -30)):
                h2 = floor_at(bsp, x + dx, y + dy, z + 60, 900)
                if h2:
                    zs.append(h2[0])
            relief = max(zs) - min(zs)
            if relief > 4:
                continue
            near = min((math.hypot(p[1].x - x, p[1].y - y), p[0]) for p in props)
            if near[0] < 40:
                continue
            out.append({"x": round(x, 1), "y": round(y, 1), "z": round(z, 3), "mat": mat,
                        "relief": round(relief, 2), "near_d": round(near[0], 1), "near_m": near[1],
                        "r": r, "deg": deg, "min_z": round(min(zs), 3), "max_z": round(max(zs), 3)})
    print(f"TIRE_SITES={len(out)}")
    for o in sorted(out, key=lambda o: (o["relief"], -o["near_d"]))[:20]:
        print(f"r={o['r']:3d} deg={o['deg']:3d} x={o['x']:9.1f} y={o['y']:9.1f} z={o['z']:9.2f} {o['mat']:22s} "
              f"relief={o['relief']:4.1f} z[{o['min_z']},{o['max_z']}] clear={o['near_d']:5.1f}({o['near_m']})")
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("WROTE", OUT)


if __name__ == "__main__":
    main()
