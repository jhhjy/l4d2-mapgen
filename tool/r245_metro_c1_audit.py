# -*- coding: utf-8 -*-
"""R245：metro_c1 站台/黄线只读审计。

只读 VMF，不写回、不编译、不启动游戏。
目标：确认是否存在与 R244 metro_c2 同类的下层站台边缘黄线；
若存在，记录 brush id、包围盒、顶面高度与旧材质面数，供单点替换决策。
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from srctools import vmf

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAP = ROOT / "maps" / "campaign" / "metro_c1.vmf"
OUT = ROOT / "reports" / "r245_metro_c1_audit.json"

OLD_MAT = "concrete/street_overlay_parkingstripe"
KEY_MATS = ("parkingstripe", "metro_floor", "metro_wall_tile", "metal")


def bbox_text(brush) -> list[float]:
    """把 srctools 包围盒转成 JSON 友好的六元组。"""
    mn, mx = brush.get_bbox()
    return [round(v, 3) for v in (mn.x, mn.y, mn.z, mx.x, mx.y, mx.z)]


def main() -> int:
    doc = vmf.VMF.parse(MAP)

    classes = Counter(str(ent["classname"]) for ent in doc.entities)
    # 轨道/站台相关实体单列，避免把静态装饰误判为可动轨道。
    related_ents = []
    for ent in doc.entities:
        cls = str(ent["classname"])
        model = str(ent["model"])
        target = str(ent["targetname"])
        if cls in {"func_train", "func_tracktrain", "path_track"} or any(
            key in (model + " " + target).lower()
            for key in ("track", "train", "rail", "platform", "station", "bench")
        ):
            related_ents.append({
                "id": str(ent["id"]),
                "classname": cls,
                "targetname": target,
                "model": model,
                "origin": str(ent["origin"]),
                "angles": str(ent["angles"]),
            })

    # 所有带旧 parkingstripe 的 brush；逐面计数，决定能否只换材质。
    stripes = []
    for brush in doc.brushes:
        mn, mx = brush.get_bbox()
        sides = [side for side in brush.sides if str(side.mat) == OLD_MAT]
        if not sides:
            continue
        mat_count = Counter(str(side.mat) for side in brush.sides)
        stripes.append({
            "id": brush.id,
            "bbox": bbox_text(brush),
            "top_z": round(mx.z, 3),
            "height": round(mx.z - mn.z, 3),
            "area_xy": round(max(0.0, (mx.x - mn.x) * (mx.y - mn.y)), 2),
            "old_material_faces": len(sides),
            "materials": dict(sorted(mat_count.items())),
        })

    # 薄而水平、顶面位于平台层附近的候选；不硬编码单一 z，先给分布。
    thin_horizontal = []
    for brush in doc.brushes:
        mn, mx = brush.get_bbox()
        if mx.z - mn.z > 16:
            continue
        if (mx.x - mn.x) < 64 or (mx.y - mn.y) < 64:
            continue
        mats = sorted({str(side.mat) for side in brush.sides})
        thin_horizontal.append({
            "id": brush.id,
            "bbox": bbox_text(brush),
            "top_z": round(mx.z, 3),
            "materials": mats,
        })

    result = {
        "round": "R245",
        "map": "metro_c1",
        "vmf": str(MAP),
        "brush_count": len(doc.brushes),
        "entity_count": len(doc.entities),
        "classes": dict(sorted(classes.items())),
        "related_entities": related_ents,
        "parkingstripe_brushes": sorted(stripes, key=lambda row: (row["top_z"], row["id"])),
        "thin_horizontal_count": len(thin_horizontal),
        "thin_horizontal_sample": sorted(thin_horizontal, key=lambda row: row["top_z"])[:60],
        "checks": {
            "has_tracktrain_class": any(e["classname"] == "func_tracktrain" for e in related_ents),
            "has_path_track_class": any(e["classname"] == "path_track" for e in related_ents),
            "parkingstripe_brushes": len(stripes),
            "parkingstripe_faces": sum(row["old_material_faces"] for row in stripes),
            "parkingstripe_top_z_min": min((row["top_z"] for row in stripes), default=None),
            "parkingstripe_top_z_max": max((row["top_z"] for row in stripes), default=None),
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"brushes={len(doc.brushes)} ents={len(doc.entities)}")
    print(f"parkingstripe_brushes={len(stripes)} faces={sum(row['old_material_faces'] for row in stripes)}")
    for row in sorted(stripes, key=lambda item: (item["top_z"], item["id"])):
        print(row)
    print("thin horizontal sample:")
    for row in sorted(thin_horizontal, key=lambda item: item["top_z"])[:20]:
        print(row)
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
