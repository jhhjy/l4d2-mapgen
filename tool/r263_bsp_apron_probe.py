# -*- coding: utf-8 -*-
"""R263：检查新侧坡 brush 是否真实进入 BSP、碰撞是否闭合。

只读：加载正式 maze_alone.bsp，用 brush 平面点包含测试；
不改 BSP/NAV，不启动游戏。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from srctools.bsp import BSP
from srctools.math import Vec

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP_PATH = ROOT / "maps" / "maze_alone.bsp"
OUT = ROOT / "reports" / "r263_bsp_apron_probe.json"


def contains(brush, p: Vec) -> bool:
    """BSP brush 平面法线朝外：n·p <= dist 视为在内部。"""
    for side in brush.sides:
        n = side.plane.normal
        if n.dot(p) > side.plane.dist + 0.1:
            return False
    return True


def main() -> int:
    """按候选点打印 BSP brush 命中，并找出新侧坡候选。"""
    bsp = BSP(BSP_PATH)
    points = [
        ("entry_low", Vec(2220, 1542, 2)),
        ("entry_edge", Vec(2238, 1542, 2)),
        ("apron_mid", Vec(2210, 1587, 40)),
        ("apron_high", Vec(2210, 1630, 70)),
        ("apron_above_mid", Vec(2210, 1587, 50)),
        ("east_open", Vec(2250, 1587, 2)),
        ("north_open", Vec(2210, 1650, 1)),
        ("south_block", Vec(2210, 1530, 1)),
        ("post_removed", Vec(2175, 1638, 100)),
        ("main_join", Vec(2168, 1638, 80)),
    ]
    hits = []
    for name, p in points:
        rows = []
        for idx, brush in enumerate(bsp.brushes):
            if not contains(brush, p):
                continue
            mats = sorted({str(side.texinfo._info.mat) for side in brush.sides})
            if "TOOLS/TOOLSTRIGGER" in mats:
                continue
            rows.append({
                "index": idx,
                "contents": str(brush.contents),
                "materials": mats,
                "sides": len(brush.sides),
            })
        hits.append({"tag": name, "point": [p.x, p.y, p.z], "hits": rows})

    # 新侧坡应有斜面法线（y/z 分量同时明显），且材质为钢花纹板。
    candidates = []
    for idx, brush in enumerate(bsp.brushes):
        mats = sorted({str(side.texinfo._info.mat) for side in brush.sides})
        slope = []
        for side in brush.sides:
            n = side.plane.normal
            if abs(n.y) > 0.2 and abs(n.z) > 0.2:
                slope.append({
                    "normal": [round(n.x, 3), round(n.y, 3), round(n.z, 3)],
                    "dist": round(side.plane.dist, 3),
                })
        if slope and "metal/metalfloor001a" in mats:
            candidates.append({
                "index": idx,
                "materials": mats,
                "sides": len(brush.sides),
                "slope_sides": slope,
            })

    audit = {
        "bsp": str(BSP_PATH),
        "bytes": BSP_PATH.stat().st_size,
        "sha256": hashlib.sha256(BSP_PATH.read_bytes()).hexdigest().upper(),
        "brush_count": len(bsp.brushes),
        "slope_candidates": candidates,
        "point_hits": hits,
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"brush_count={len(bsp.brushes)} slope_candidates={len(candidates)}")
    for c in candidates:
        print(f"CAND idx={c['index']} sides={c['sides']} slope={c['slope_sides']}")
    for h in hits:
        ids = [str(x["index"]) for x in h["hits"]]
        mats = [",".join(x["materials"]) for x in h["hits"]]
        print(f"POINT {h['tag']} {h['point']} hits={ids} mats={mats}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
