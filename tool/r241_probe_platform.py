# -*- coding: utf-8 -*-
"""R241：metro_c2 站台面/道具接地只读探针。

只读 BSP/VMF，不写回、不编译、不启动游戏。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))

from srctools import Vec, vmf
from srctools.bsp import BSP
from r92_island_c3_groundfix import floor_at, model_hull  # noqa: E402

MAP = ROOT / "maps" / "campaign" / "metro_c2"
OUT = ROOT / "reports" / "r241_metro_c2_platform_probe.json"
POINTS = [
    ("spawn", -3724.56, 2796.69, -650.0),
    ("bench_1", -2900.0, 230.0, -620.0),
    ("bench_2", -2450.0, 230.0, -620.0),
    ("bench_3", -2050.0, 230.0, -620.0),
    ("trash", -2675.0, 210.0, -630.0),
    ("newspaper", -2820.0, 330.0, -630.0),
    ("platform_front", -2450.0, 450.0, -620.0),
    ("platform_back", -2450.0, 0.0, -620.0),
]


def main() -> int:
    bsp = BSP(str(MAP.with_suffix(".bsp")))
    doc = vmf.VMF.parse(MAP.with_suffix(".vmf"))

    points = []
    for name, x, y, z in POINTS:
        hit = floor_at(bsp, x, y, z, -900.0)
        points.append({
            "name": name,
            "xy": [x, y],
            "floor_z": hit[0] if hit else None,
            "floor_mat": hit[1] if hit else None,
        })

    hulls = {}
    for model in (
        "models/props_trainstation/bench_indoor001a.mdl",
        "models/props_interiors/trashcan01.mdl",
        "models/props/cs_militia/newspaperstack01.mdl",
    ):
        h = model_hull(model)
        hulls[model] = {
            "hull_min": [round(v, 4) for v in h[0]] if h else None,
            "hull_max": [round(v, 4) for v in h[1]] if h else None,
        }

    platform_brushes = []
    for brush in doc.brushes:
        mn, mx = brush.get_bbox()
        area = max(0.0, (mx.x - mn.x) * (mx.y - mn.y))
        # 站台面可能被切成很多块，降低面积阈值。
        if area < 15_000 or (mx.z - mn.z) > 96:
            continue
        if not (-685.0 <= mx.z <= -650.0):
            continue
        mats = sorted({str(side.mat) for side in brush.sides})
        platform_brushes.append({
            "id": brush.id,
            "bbox": [round(v, 2) for v in (mn.x, mn.y, mn.z, mx.x, mx.y, mx.z)],
            "top_z": round(mx.z, 2),
            "area_xy": round(area, 2),
            "materials": mats,
        })
    platform_brushes.sort(key=lambda r: r["area_xy"], reverse=True)

    result = {
        "map": "metro_c2",
        "bsp_bytes": MAP.with_suffix(".bsp").stat().st_size,
        "points": points,
        "model_hulls": hulls,
        "platform_brushes": platform_brushes[:50],
        "platform_brush_count": len(platform_brushes),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2)[:12000])
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
