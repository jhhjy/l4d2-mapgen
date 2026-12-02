# -*- coding: utf-8 -*-
"""R241：metro_c2 站台/候车室只读几何审计。

目的：
1. 找出大面积水平刷面（地板、站台、轨道坑），判断站台边缘坐标；
2. 找出出生点、站台长椅、列车/路径实体；
3. 不写回、不编译、不启动游戏。
"""
from __future__ import annotations

import json
from pathlib import Path
from collections import Counter, defaultdict

from srctools import vmf

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAP = ROOT / "maps" / "campaign" / "metro_c2.vmf"
OUT = ROOT / "reports" / "r241_metro_c2_probe.json"

# 只保留可能构成站台/候车室地板的水平大面，避免输出几千个小刷面。
AREA_MIN = 300_000.0
Z_MIN, Z_MAX = -820.0, -380.0


def main() -> int:
    doc = vmf.VMF.parse(MAP)
    floors = []
    mat_area = defaultdict(float)
    for brush in doc.brushes:
        mn, mx = brush.get_bbox()
        dz = mx.z - mn.z
        area = max(0.0, (mx.x - mn.x) * (mx.y - mn.y))
        # 只收薄的水平大刷面；地板厚度通常 8~64。
        if area < AREA_MIN or dz > 96:
            continue
        if not (Z_MIN <= mx.z <= Z_MAX):
            continue
        mats = sorted({str(side.mat) for side in brush.sides})
        floors.append({
            "id": brush.id,
            "bbox": [round(v, 2) for v in (mn.x, mn.y, mn.z, mx.x, mx.y, mx.z)],
            "top_z": round(mx.z, 2),
            "area_xy": round(area, 2),
            "materials": mats,
        })
        for mat in mats:
            mat_area[mat] += area
    floors.sort(key=lambda r: r["area_xy"], reverse=True)

    ents = []
    for ent in doc.entities:
        cls = str(ent["classname"])
        if cls in {
            "info_player_start", "info_survivor_position", "func_train",
            "path_track", "func_tracktrain", "prop_dynamic", "prop_static",
            "env_fog_controller", "light", "light_spot",
        }:
            item = {
                "id": ent["id"],
                "classname": cls,
                "targetname": str(ent["targetname"]),
                "model": str(ent["model"]),
                "origin": str(ent["origin"]),
                "angles": str(ent["angles"]),
            }
            if cls in {"info_player_start", "info_survivor_position", "func_train", "path_track", "func_tracktrain"}:
                ents.append(item)
        # 站台长椅/垃圾桶/报纸的已知目标名单独保留。
        tn = str(ent["targetname"])
        if tn and any(k in tn for k in ("platform_", "station_", "floor_newspaper", "r126_detail_", "r164_")):
            ents.append({
                "id": ent["id"],
                "classname": cls,
                "targetname": tn,
                "model": str(ent["model"]),
                "origin": str(ent["origin"]),
                "angles": str(ent["angles"]),
            })

    result = {
        "map": "metro_c2",
        "vmf": str(MAP),
        "brush_count": len(doc.brushes),
        "entity_count": len(doc.entities),
        "floors": floors[:40],
        "materials_by_area": [
            {"material": k, "area_xy": round(v, 2)}
            for k, v in sorted(mat_area.items(), key=lambda kv: kv[1], reverse=True)[:20]
        ],
        "entities": ents,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"brushes={len(doc.brushes)} ents={len(doc.entities)} floors={len(floors)}")
    print("top floors:")
    for r in floors[:15]:
        print(r)
    print("entities:")
    for e in ents:
        print(e)
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
