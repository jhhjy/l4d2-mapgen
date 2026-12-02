# -*- coding: utf-8 -*-
"""R275：maze_alone 低区坡脚只读几何审计。

目标：确认 R269 长坡（x2184..2380 / y1628..1688 / z0..88）的坡底东端 x2380
与低区地面之间，是否存在实体台阶、立面或悬空；只读 VMF，不写任何地图文件。

输出：reports/r275_ramp_foot_geom.json
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from srctools import VMF
from srctools.vmf import Solid

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_alone.vmf"
OUT = ROOT / "reports" / "r275_ramp_foot_geom.json"

# 关注盒：坡体与坡脚东侧低区地面；留出余量，避免漏掉贴边 brush。
BOX_MIN = (2140.0, 1560.0, -24.0)
BOX_MAX = (2440.0, 1740.0, 120.0)


def bbox(solid: Solid) -> tuple[float, float, float, float, float, float]:
    """把 solid 包围盒转成纯浮点六元组。"""
    lo, hi = solid.get_bbox()
    return (lo.x, lo.y, lo.z, hi.x, hi.y, hi.z)


def overlaps(b: tuple) -> bool:
    """判断包围盒是否与关注盒相交。"""
    return not (
        b[3] < BOX_MIN[0] or b[0] > BOX_MAX[0]
        or b[4] < BOX_MIN[1] or b[1] > BOX_MAX[1]
        or b[5] < BOX_MIN[2] or b[2] > BOX_MAX[2]
    )


def top_side(solid: Solid):
    """找出法线 z 最大的面，即最朝上的面。"""
    best = None
    best_nz = -2.0
    for side in solid.sides:
        n = side.normal()
        if n.z > best_nz:
            best_nz = n.z
            best = (side, n)
    return best


def top_info(solid: Solid) -> dict:
    """返回最朝上面的法线 z、材质与 UV 缩放。"""
    got = top_side(solid)
    if got is None:
        return {"normal_z": None, "material": None}
    side, n = got
    return {
        "normal_z": round(n.z, 6),
        "material": side.mat,
        "uaxis_scale": round(side.uaxis.scale, 3),
        "vaxis_scale": round(side.vaxis.scale, 3),
    }


def slope_deg(solid: Solid) -> float | None:
    """按最朝上面的法线计算坡度（与水平面夹角）。"""
    got = top_side(solid)
    if got is None:
        return None
    n = got[1]
    return round(math.degrees(math.acos(max(-1.0, min(1.0, n.z)))), 3)


def describe(solid: Solid, kind: str, targetname: str = "") -> dict:
    """统一输出一条 solid 摘要。"""
    b = bbox(solid)
    return {
        "kind": kind,
        "targetname": targetname,
        "id": solid.id,
        "bbox": [round(v, 3) for v in b],
        "top": top_info(solid),
        "slope_deg": slope_deg(solid),
        "sides": len(solid.sides),
    }


def main() -> int:
    """解析 VMF，输出关注盒内 solid 明细与坡脚台阶候选。"""
    vmf = VMF.parse(VMF_PATH)
    rows = []

    for solid in vmf.spawn.solids:
        if overlaps(bbox(solid)):
            rows.append(describe(solid, "world"))

    for ent in vmf.entities:
        cls = ent["classname"]
        if not ent.solids:
            continue
        for solid in ent.solids:
            if overlaps(bbox(solid)):
                rows.append(describe(solid, cls, ent["targetname"]))

    # 坡脚东端候选：覆盖 x>=2370、与坡体 y 区间相交、顶面 z>1.5 的 brush。
    lip = [
        r for r in rows
        if r["bbox"][3] >= 2370.0 and r["bbox"][0] <= 2405.0
        and r["bbox"][1] < 1690.0 and r["bbox"][4] > 1626.0
        and r["bbox"][5] > 1.5
    ]
    lip.sort(key=lambda r: r["bbox"][5])

    # 坡体本身：找 x2184..2380 且顶面明显倾斜的 brush。
    ramps = [
        r for r in rows
        if r["bbox"][0] >= 2178.0 and r["bbox"][3] <= 2386.0
        and r["bbox"][1] <= 1640.0 and r["bbox"][4] >= 1676.0
        and r["slope_deg"] is not None and r["slope_deg"] > 5.0
    ]

    result = {
        "round": "R275",
        "map": "maze_alone",
        "vmf_bytes": VMF_PATH.stat().st_size,
        "box": {"min": BOX_MIN, "max": BOX_MAX},
        "solid_count": len(rows),
        "ramp_solids": ramps,
        "foot_east_lip_candidates": lip,
        "foot_east_lip_top_z": [r["bbox"][5] for r in lip],
        "solids": rows,
        "note": "坡体顶面按 R269 记录应从 x2184 z88 斜降到 x2380 z1；x>=2370 且顶面 z>1.5 的 brush 才可能形成台阶。",
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "solid_count": len(rows),
        "ramp_solids": len(ramps),
        "lip_candidates": len(lip),
        "lip_top_z": result["foot_east_lip_top_z"],
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
