# -*- coding: utf-8 -*-
"""R274：只读审计 maze_c2 的 info_player_start 与周围 brush。

目的：解释为什么本地玩家进入旁观者，而不是幸存者。
不修改 VMF；只输出出生点、附近 world/entity brush 与来源。
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from srctools.vmf import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_c2.vmf"
OUT = ROOT / "reports" / "r274_spawn_audit.json"

SPAWN = (1920.0, -200.0, 32.0)
MARGIN = 96.0  # 只用于粗筛附近 brush，不等于精确碰撞判定。


def bbox(solid):
    """返回 brush 轴对齐包围盒；失败返回 None。"""
    try:
        lo, hi = solid.get_bbox()
        return (lo.x, lo.y, lo.z, hi.x, hi.y, hi.z)
    except Exception:
        return None


def near(b):
    """粗筛：与出生点距离不超过 MARGIN 的包围盒。"""
    if b is None:
        return False
    return (
        b[0] - MARGIN <= SPAWN[0] <= b[3] + MARGIN
        and b[1] - MARGIN <= SPAWN[1] <= b[4] + MARGIN
        and b[2] - MARGIN <= SPAWN[2] <= b[5] + MARGIN
    )


def inside_bbox(b):
    """粗判：出生点是否落在 brush 包围盒内。"""
    return bool(b and b[0] <= SPAWN[0] <= b[3]
                and b[1] <= SPAWN[1] <= b[4]
                and b[2] <= SPAWN[2] <= b[5])


def materials(solid):
    """收集材质名，便于识别 trigger/工具纹理。"""
    return sorted({side.mat.casefold() for side in solid.sides})


def main() -> int:
    """解析 VMF，输出出生点和附近 brush 的只读审计。"""
    vmf = VMF.parse(str(VMF_PATH))
    spawns = []
    for ent in vmf.entities:
        cls = ent.get("classname", "")
        if cls.startswith("info_player"):
            spawns.append({
                "id": ent.id,
                "classname": cls,
                "origin": ent.get("origin", ""),
                "targetname": ent.get("targetname", ""),
                "spawnflags": ent.get("spawnflags", ""),
                "angles": ent.get("angles", ""),
            })

    rows = []
    for solid in vmf.brushes:
        b = bbox(solid)
        if near(b):
            rows.append({
                "owner": "world",
                "classname": "worldspawn",
                "targetname": "",
                "id": solid.id,
                "bbox": [round(v, 2) for v in b],
                "dims": [round(b[3] - b[0], 2), round(b[4] - b[1], 2), round(b[5] - b[2], 2)],
                "contains_spawn_bbox": inside_bbox(b),
                "materials": materials(solid)[:8],
            })
    for ent in vmf.entities:
        if not ent.is_brush:
            continue
        for solid in ent.solids:
            b = bbox(solid)
            if near(b):
                rows.append({
                    "owner": "entity",
                    "classname": ent["classname"],
                    "targetname": ent.get("targetname", ""),
                    "id": solid.id,
                    "bbox": [round(v, 2) for v in b],
                    "dims": [round(b[3] - b[0], 2), round(b[4] - b[1], 2), round(b[5] - b[2], 2)],
                    "contains_spawn_bbox": inside_bbox(b),
                    "materials": materials(solid)[:8],
                })
    rows.sort(key=lambda r: (r["bbox"][1], r["bbox"][0], r["bbox"][2]))

    result = {
        "round": "R274",
        "map": "maze_c2",
        "vmf": str(VMF_PATH),
        "spawn_guess": list(SPAWN),
        "spawns": spawns,
        "near_count": len(rows),
        "bbox_contains_spawn_count": sum(1 for r in rows if r["contains_spawn_bbox"]),
        "near_solids": rows,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
