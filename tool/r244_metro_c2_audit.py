# -*- coding: utf-8 -*-
"""R244：metro_c2 站台/轨道坑只读审计。

只读 VMF，不写回、不编译、不启动游戏。
重点：
1. 检查是否存在 func_tracktrain/path_track/轨道或列车模型；
2. 统计四组站台之间的沟槽底面、材质、宽度；
3. 检查是否已有钢轨/枕木/站台边缘设施，避免重复施工。
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

from srctools import vmf

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAP = ROOT / "maps" / "campaign" / "metro_c2.vmf"
OUT = ROOT / "reports" / "r244_metro_c2_track_audit.json"

# 站台顶面 -672，沟槽底 -768；只扫描这一层附近的实心刷面。
Z_FLOOR_MIN = -800.0
Z_FLOOR_MAX = -720.0
KEYWORDS = re.compile(r"(?i)(track|train|rail|sleeper|tie|platform|station)")


def bbox_text(brush) -> list[float]:
    mn, mx = brush.get_bbox()
    return [round(v, 3) for v in (mn.x, mn.y, mn.z, mx.x, mx.y, mx.z)]


def main() -> int:
    doc = vmf.VMF.parse(MAP)

    classes = Counter(str(ent["classname"]) for ent in doc.entities)
    related_ents = []
    for ent in doc.entities:
        cls = str(ent["classname"])
        model = str(ent["model"])
        target = str(ent["targetname"])
        if cls in {"func_train", "func_tracktrain", "path_track"} or KEYWORDS.search(model + " " + target):
            related_ents.append({
                "id": str(ent["id"]),
                "classname": cls,
                "targetname": target,
                "model": model,
                "origin": str(ent["origin"]),
                "angles": str(ent["angles"]),
            })

    # 收所有低层薄刷面，按材质和位置分组。
    low_floors = []
    for brush in doc.brushes:
        mn, mx = brush.get_bbox()
        dz = mx.z - mn.z
        if dz > 96 or mx.z < Z_FLOOR_MIN or mx.z > Z_FLOOR_MAX:
            continue
        area = max(0.0, (mx.x - mn.x) * (mx.y - mn.y))
        if area < 10000:
            continue
        mats = sorted({str(side.mat) for side in brush.sides})
        low_floors.append({
            "id": brush.id,
            "bbox": bbox_text(brush),
            "top_z": round(mx.z, 3),
            "area_xy": round(area, 2),
            "materials": mats,
        })

    # 站台黄线/钢轨/金属刷面单独列出，便于判断现有边缘设施。
    edge_brushes = []
    for brush in doc.brushes:
        mn, mx = brush.get_bbox()
        mats = sorted({str(side.mat) for side in brush.sides})
        joined = " ".join(mats)
        if KEYWORDS.search(joined) or "parkingstripe" in joined:
            edge_brushes.append({
                "id": brush.id,
                "bbox": bbox_text(brush),
                "top_z": round(mx.z, 3),
                "materials": mats,
            })

    result = {
        "map": "metro_c2",
        "vmf": str(MAP),
        "brush_count": len(doc.brushes),
        "entity_count": len(doc.entities),
        "classes": dict(sorted(classes.items())),
        "related_entities": related_ents,
        "low_floors": low_floors,
        "edge_or_rail_brushes": edge_brushes,
        "checks": {
            "has_tracktrain_class": any(e["classname"] == "func_tracktrain" for e in related_ents),
            "has_path_track_class": any(e["classname"] == "path_track" for e in related_ents),
            "related_entity_count": len(related_ents),
            "edge_brush_count": len(edge_brushes),
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"brushes={len(doc.brushes)} ents={len(doc.entities)}")
    print(f"related_entities={len(related_ents)} edge_brushes={len(edge_brushes)}")
    print("low floors:")
    for row in sorted(low_floors, key=lambda r: r["area_xy"], reverse=True)[:20]:
        print(row)
    print("edge/rail brushes:")
    for row in edge_brushes[:30]:
        print(row)
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
