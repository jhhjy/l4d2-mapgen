# -*- coding: utf-8 -*-
"""R232 第五探针：island_c2 出生点周边 100 步精细地形。

只读；找台地边缘的平缓沙面，并标出到最近道具/悬崖的距离。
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
OUT = ROOT / "reports" / "r232_probe_local.json"
SPAWN = Vec(-2318.26, -2374.84, 1237.86)


def main() -> None:
    """打印 100 步局部网格。"""
    bsp = BSP(str(BSP_PATH))
    props = [(str(p.model).split("#")[0], Vec(p.origin)) for p in bsp.props]
    rows = []
    for ix in range(-30, -15):
        for iy in range(-31, -15):
            x, y = ix * 100, iy * 100
            h = floor_at(bsp, x, y, 1500, 400)
            if not h:
                continue
            z, mat = round(h[0], 1), h[1]
            # 到悬崖：向四周 150 单位探，落差 >120 记为崖边
            cliff = None
            for dx, dy in ((150, 0), (-150, 0), (0, 150), (0, -150)):
                h2 = floor_at(bsp, x + dx, y + dy, z + 60, 300)
                if not h2:
                    cliff = "void"
                    break
                if z - h2[0] > 120:
                    cliff = f"drop{int(z - h2[0])}"
                    break
            near = min((math.hypot(p[1].x - x, p[1].y - y), p[0]) for p in props)
            rows.append({"x": x, "y": y, "z": z, "mat": mat, "cliff": cliff,
                         "near_d": round(near[0], 1), "near_m": near[1]})
    print("--- z grid rows=x, cols=y (100 step) ---")
    for ix in range(-30, -15):
        line = []
        for iy in range(-31, -15):
            r = next((r for r in rows if r["x"] == ix * 100 and r["y"] == iy * 100), None)
            line.append(f"{r['z']:6.0f}" if r else "  ----")
        print(f"x={ix * 100:6d} " + " ".join(line))
    print("y cols: " + " ".join(f"{iy * 100:6d}" for iy in range(-31, -16)))
    print("--- cliff-adjacent flat cells (cliff and near_d>=80) ---")
    for r in rows:
        if r["cliff"] and r["near_d"] >= 80:
            d = math.hypot(r["x"] - SPAWN.x, r["y"] - SPAWN.y)
            print(f"x={r['x']:7d} y={r['y']:7d} z={r['z']:7.1f} {r['mat']:22s} cliff={r['cliff']:9s} clear={r['near_d']:6.1f} dspawn={d:5.0f}")
    print("--- sand cells with clearance >=100 ---")
    for r in rows:
        if "sand" in r["mat"] and r["near_d"] >= 100:
            d = math.hypot(r["x"] - SPAWN.x, r["y"] - SPAWN.y)
            print(f"x={r['x']:7d} y={r['y']:7d} z={r['z']:7.1f} cliff={str(r['cliff']):9s} clear={r['near_d']:6.1f} dspawn={d:5.0f}")
    OUT.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    print("WROTE", OUT)


if __name__ == "__main__":
    main()
