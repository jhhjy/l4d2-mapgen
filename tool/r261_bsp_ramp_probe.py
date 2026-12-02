# -*- coding: utf-8 -*-
"""R261：只读检查 BSP 中新钢坡的 brush 平面与点包含关系。

目的：NAV 查询显示坡面无 nav 面；先确认坡体是否真的进入 BSP，
以及楔形内部/上方点的 brush 命中，避免把“坡在”误判成“nav 不生成”。
"""
from __future__ import annotations

import json
from pathlib import Path

from srctools.bsp import BSP
from srctools.math import Vec

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP_PATH = ROOT / "maps" / "maze_alone.bsp"
OUT = ROOT / "reports" / "r261_bsp_ramp_probe.json"


def contains(brush, p: Vec) -> bool:
    """BSP brush 平面法线朝外：n·p <= dist 视为在实体内部。"""
    for side in brush.sides:
        n = side.plane.normal
        if n.dot(p) > side.plane.dist + 0.1:
            return False
    return True


def main() -> int:
    bsp = BSP(BSP_PATH)
    candidates = []
    for i, brush in enumerate(bsp.brushes):
        mats = sorted({str(s.texinfo._info.mat) for s in brush.sides})
        # 找出含斜面的 brush：法线 y/z 分量同时明显，或材质是钢梯/钢板。
        slope_sides = []
        for s in brush.sides:
            n = s.plane.normal
            if abs(n.y) > 0.2 and abs(n.z) > 0.2:
                slope_sides.append({"normal": [round(n.x, 3), round(n.y, 3), round(n.z, 3)], "dist": round(s.plane.dist, 3)})
        if slope_sides or ("metal/metalfloor001a" in mats and any("metal" in m for m in mats)):
            # 限制在楼梯井附近：所有平面 dist 粗略过滤 x/y；候选不会太多。
            candidates.append({
                "index": i,
                "contents": str(brush.contents),
                "materials": mats,
                "slope_sides": slope_sides,
                "sides": [
                    {"normal": [round(s.plane.normal.x, 2), round(s.plane.normal.y, 2), round(s.plane.normal.z, 2)],
                     "dist": round(s.plane.dist, 2), "mat": str(s.texinfo._info.mat)}
                    for s in brush.sides
                ],
            })

    points = [
        ("ramp_inside_low", Vec(2142, 1540, 5)),
        ("ramp_inside_mid", Vec(2142, 1660, 50)),
        ("ramp_inside_high", Vec(2142, 1750, 100)),
        ("ramp_above_mid", Vec(2142, 1660, 110)),
        ("ramp_above_high", Vec(2142, 1750, 175)),
        ("ramp_bottom_edge", Vec(2142, 1529, 1)),
        ("ramp_top_edge", Vec(2142, 1790, 191)),
        ("deck", Vec(2142, 1880, 192)),
    ]
    hits = []
    for name, p in points:
        hit_brushes = []
        for i, brush in enumerate(bsp.brushes):
            if contains(brush, p):
                mats = sorted({str(s.texinfo._info.mat) for s in brush.sides})
                hit_brushes.append({"index": i, "contents": str(brush.contents), "materials": mats})
        hits.append({"tag": name, "point": [p.x, p.y, p.z], "hits": hit_brushes})

    result = {
        "bsp": str(BSP_PATH),
        "bsp_bytes": BSP_PATH.stat().st_size,
        "brush_count": len(bsp.brushes),
        "candidates": candidates,
        "point_hits": hits,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"brush_count={len(bsp.brushes)} candidates={len(candidates)}")
    for c in candidates:
        print(f"idx={c['index']} mats={','.join(c['materials'])} slope={c['slope_sides']}")
    for h in hits:
        ids = [str(x["index"]) for x in h["hits"]]
        print(f"POINT {h['tag']} {h['point']} hits={ids}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
