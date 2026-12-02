# -*- coding: utf-8 -*-
"""R241：skyscraper_c1 出生街面黑色矩形只读定位。

只读 VMF/BSP，不写回、不编译、不启动游戏。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))

from srctools import Vec, vmf
from srctools.bsp import BSP
from r92_island_c3_groundfix import floor_at  # noqa: E402

MAP = ROOT / "maps" / "campaign" / "skyscraper_c1"
OUT = ROOT / "reports" / "r241_skyscraper_c1_blackmat_probe.json"

# VMF/BSP 出生实体为 -1346.2,-1309.97,607；玩家视点再加约 50。
# R180 截图里看似 -13146 是字体误读，不能按那个坐标采样。
SPAWN = Vec(-1346.20, -1309.97, 657.63)
SAMPLE = [
    ("spawn", SPAWN.x, SPAWN.y),
    ("left", SPAWN.x - 250, SPAWN.y),
    ("right", SPAWN.x + 250, SPAWN.y),
    ("front", SPAWN.x, SPAWN.y - 250),
    ("back", SPAWN.x, SPAWN.y + 250),
]


def main() -> int:
    bsp = BSP(str(MAP.with_suffix(".bsp")))
    doc = vmf.VMF.parse(MAP.with_suffix(".vmf"))

    samples = []
    for name, x, y in SAMPLE:
        hit = floor_at(bsp, x, y, SPAWN.z + 200, SPAWN.z - 500)
        samples.append({
            "name": name,
            "xy": [round(x, 2), round(y, 2)],
            "floor_z": round(hit[0], 2) if hit else None,
            "floor_mat": hit[1] if hit else None,
        })

    # 出生点 1200 单位内的所有实体，尤其贴花/黑色道具/刷子。
    near_ents = []
    for ent in doc.entities:
        try:
            o = ent.origin
        except Exception:
            continue
        if not o:
            continue
        d = ((o.x - SPAWN.x) ** 2 + (o.y - SPAWN.y) ** 2 + (o.z - SPAWN.z) ** 2) ** 0.5
        if d > 1500:
            continue
        near_ents.append({
            "id": ent["id"],
            "classname": str(ent["classname"]),
            "targetname": str(ent["targetname"]),
            "model": str(ent["model"]),
            "texture": str(ent["texture"]),
            "origin": [round(o.x, 2), round(o.y, 2), round(o.z, 2)],
            "distance": round(d, 2),
            "angles": str(ent["angles"]),
        })
    near_ents.sort(key=lambda r: r["distance"])

    # 出生点附近、玩家脚下高度附近的水平刷面。
    nearby_brushes = []
    for brush in doc.brushes:
        mn, mx = brush.get_bbox()
        area = max(0.0, (mx.x - mn.x) * (mx.y - mn.y))
        if area < 500:
            continue
        if not (SPAWN.x - 1500 <= mn.x <= SPAWN.x + 1500 and SPAWN.y - 1500 <= mn.y <= SPAWN.y + 1500):
            continue
        if not (SPAWN.z - 200 <= mx.z <= SPAWN.z + 100):
            continue
        mats = sorted({str(side.mat) for side in brush.sides})
        nearby_brushes.append({
            "id": brush.id,
            "bbox": [round(v, 2) for v in (mn.x, mn.y, mn.z, mx.x, mx.y, mx.z)],
            "top_z": round(mx.z, 2),
            "area_xy": round(area, 2),
            "materials": mats,
        })
    nearby_brushes.sort(key=lambda r: r["area_xy"], reverse=True)

    result = {
        "map": "skyscraper_c1",
        "bsp_bytes": MAP.with_suffix(".bsp").stat().st_size,
        "samples": samples,
        "near_entities": near_ents,
        "nearby_brushes": nearby_brushes[:40],
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2)[:16000])
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
