# -*- coding: utf-8 -*-
"""R276：maze_alone 台面（z192 走道）跌落边只读审计。

目标：找出 z192 可行走面在 x/y 方向的边界，确认 BOT 从哪一侧跌落，
并检查该侧是否已有护栏、playerclip 或 func_brush 挡边。只读 VMF。

输出：reports/r276_deck_edge_audit.json
"""
from __future__ import annotations

import json
from pathlib import Path

from srctools import VMF
from srctools.vmf import Solid

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_alone.vmf"
OUT = ROOT / "reports" / "r276_deck_edge_audit.json"

# 关注盒：台面 z192 走道及其西/南缘；BOT 在 (2030..2090, 1929..2000) 附近跌落。
BOX_MIN = (1960.0, 1800.0, 150.0)
BOX_MAX = (2280.0, 2120.0, 260.0)

# 台面标高（R275 NAV deck 中心 2137.5,1925,192.031）。
DECK_Z = 192.0


def bbox(solid: Solid) -> tuple[float, float, float, float, float, float]:
    """solid 包围盒转浮点六元组。"""
    lo, hi = solid.get_bbox()
    return (lo.x, lo.y, lo.z, hi.x, hi.y, hi.z)


def overlaps(b: tuple) -> bool:
    """与关注盒相交。"""
    return not (
        b[3] < BOX_MIN[0] or b[0] > BOX_MAX[0]
        or b[4] < BOX_MIN[1] or b[1] > BOX_MAX[1]
        or b[5] < BOX_MIN[2] or b[2] > BOX_MAX[2]
    )


def top_material(solid: Solid) -> str:
    """取法线 z 最大面的材质。"""
    best = None
    best_nz = -2.0
    for side in solid.sides:
        n = side.normal()
        if n.z > best_nz:
            best_nz = n.z
            best = side
    return best.mat if best is not None else ""


def describe(solid: Solid, kind: str, targetname: str = "", model: str = "") -> dict:
    """输出一条 solid 摘要。"""
    b = bbox(solid)
    return {
        "kind": kind,
        "targetname": targetname,
        "model": model,
        "id": solid.id,
        "bbox": [round(v, 2) for v in b],
        "top_material": top_material(solid),
        "sides": len(solid.sides),
    }


def main() -> int:
    """解析 VMF，输出台面周边 solid 与挡边实体。"""
    vmf = VMF.parse(VMF_PATH)
    rows = []

    for solid in vmf.spawn.solids:
        if overlaps(bbox(solid)):
            rows.append(describe(solid, "world"))

    for ent in vmf.entities:
        cls = ent["classname"]
        for solid in ent.solids:
            if overlaps(bbox(solid)):
                rows.append(describe(solid, cls, ent["targetname"]))

    # 台面候选：顶面在 z190..194 的 brush。
    deck = [r for r in rows if abs(r["bbox"][5] - DECK_Z) <= 2.0]
    deck_sorted = sorted(deck, key=lambda r: (r["bbox"][0], r["bbox"][1]))

    # 跌落侧（西/西南）：x<=2110 的台面边。
    west_edges = [
        {
            "id": r["id"],
            "bbox": r["bbox"],
            "top_material": r["top_material"],
        }
        for r in deck if r["bbox"][0] <= 2110.0
    ]

    # 挡边候选：关注盒内、z185..230、法线或材质像 clip/rail 的实体。
    clip_like = [
        r for r in rows
        if (r["bbox"][5] >= 185.0 and r["bbox"][2] <= 230.0)
        and ("clip" in r["top_material"].lower() or "playerclip" in r["kind"].lower()
             or "func_brush" in r["kind"].lower())
    ]

    # 静态/动态道具里的护栏模型（只记录名字，便于判断有没有既有栏杆）。
    rail_props = []
    for ent in vmf.entities:
        cls = ent["classname"]
        if cls not in ("prop_static", "prop_dynamic", "prop_dynamic_override"):
            continue
        model = ent["model"]
        if any(k in model.lower() for k in ("rail", "handrail", "fence", "guard")):
            org = ent["origin"]
            rail_props.append({
                "classname": cls,
                "model": model,
                "origin": org,
                "targetname": ent["targetname"],
            })

    result = {
        "round": "R276",
        "map": "maze_alone",
        "vmf_bytes": VMF_PATH.stat().st_size,
        "box": {"min": BOX_MIN, "max": BOX_MAX},
        "solid_count": len(rows),
        "deck_solids": deck_sorted,
        "west_edges": west_edges,
        "clip_like": clip_like,
        "rail_props_near_any": rail_props,
        "note": "只读审计；台面 z192，关注盒覆盖 BOT 跌落点 (2030..2090, 1929..2000)。",
        "solids": rows,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "solid_count": len(rows),
        "deck_solids": len(deck_sorted),
        "west_edges": len(west_edges),
        "clip_like": len(clip_like),
        "rail_props": len(rail_props),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
