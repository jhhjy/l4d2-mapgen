# -*- coding: utf-8 -*-
"""R232 第二探针：island_c2 台地边缘、水面试片与候选落点净空。

只读 BSP；网格射线找地面高度，输出沙/草/混凝土交界与最近道具距离。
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
OUT = ROOT / "reports" / "r232_probe_edges.json"
SPAWN = Vec(-2318.26, -2374.84, 1237.86)


def main() -> None:
    """打印 300 步长地面网格与水面高度。"""
    bsp = BSP(str(BSP_PATH))
    props = [(str(p.model).split("#")[0], Vec(p.origin)) for p in bsp.props]

    print("--- water faces ---")
    water = []
    for f in bsp.faces:
        mat = str(f.texinfo.mat).lower()
        if "water" not in mat:
            continue
        vs = []
        for e in f.edges:
            for v in (e.a, e.b):
                if all((v - o).len() > 1e-3 for o in vs):
                    vs.append(v)
        if len(vs) < 3:
            continue
        c = sum(vs, Vec()) / len(vs)
        water.append({"mat": mat, "z": round(c.z, 1), "c": [round(c.x, 0), round(c.y, 0)],
                      "n": [round(f.plane.normal.x, 2), round(f.plane.normal.y, 2), round(f.plane.normal.z, 2)]})
    zs = sorted({w["z"] for w in water})
    print(f"WATER_FACES={len(water)} distinct_z={zs[:12]} ... top={zs[-6:] if zs else []}")
    for w in water[:8]:
        print(w)

    print("--- ground grid (z from 1600 down to 300) ---")
    rows = []
    x0 = -3500
    y0 = -3300
    for ix in range(11):
        for iy in range(11):
            x = x0 + ix * 300
            y = y0 + iy * 300
            hit = floor_at(bsp, x, y, 1600, 300)
            if not hit:
                continue
            z, mat = round(hit[0], 1), hit[1]
            near = min((math.hypot(p[1].x - x, p[1].y - y), p[0]) for p in props)
            rows.append({"x": x, "y": y, "z": z, "mat": mat, "near_d": round(near[0], 1), "near_m": near[1]})
    for x in range(11):
        line = []
        for y in range(11):
            r = next((r for r in rows if r["x"] == x0 + x * 300 and r["y"] == y0 + y * 300), None)
            line.append(f"{r['z']:7.0f}" if r else "   ----")
        print(f"x={x0 + x * 300:6d} " + " ".join(line))
    print("row header y: " + " ".join(f"{y0 + i * 300:7d}" for i in range(11)))

    print("--- sand/grass cells with clearance >= 120 ---")
    for r in sorted(rows, key=lambda r: -r["near_d"]):
        if r["near_d"] >= 120 and ("sand" in r["mat"] or "grass" in r["mat"]):
            d_spawn = math.hypot(r["x"] - SPAWN.x, r["y"] - SPAWN.y)
            print(f"x={r['x']:6d} y={r['y']:6d} z={r['z']:7.1f} {r['mat']:24s} clear={r['near_d']:6.1f} dspawn={d_spawn:6.0f}")

    OUT.write_text(json.dumps({"water": water[:200], "grid": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("WROTE", OUT)


if __name__ == "__main__":
    main()
