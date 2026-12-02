# -*- coding: utf-8 -*-
"""R266：maze_c2 中央庭院补 4 级台阶的只读几何审计。

只读脚本：不修改 VMF/BSP/NAV。
目的：R255 的 1/3 BOT 停在中央庭院 z0，被 U 台南横台 32 高台身挡住；
先确认在庭院南侧、南横台前补一组 4 级台阶不会与现有 solid 冲突。
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from srctools.vmf import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "campaign" / "maze_c2.vmf"
OUT = ROOT / "reports" / "r266_maze_c2_stair_audit.json"

# 候选台阶：x1880..1960，y1576..1640，z0..32。
# 4 级、每级 8 高 / 16 深；最上一级与南横台 z32 顶面在 y1640 接缝。
CANDIDATES = [
    ("r266_center_stair_1", 1880, 1960, 1576, 1592, 0, 8),
    ("r266_center_stair_2", 1880, 1960, 1592, 1608, 0, 16),
    ("r266_center_stair_3", 1880, 1960, 1608, 1624, 0, 24),
    ("r266_center_stair_4", 1880, 1960, 1624, 1640, 0, 32),
]


def sha(data: bytes) -> str:
    """返回大写 SHA256，便于把审计绑定到具体字节。"""
    return hashlib.sha256(data).hexdigest().upper()


def bbox_tuple(solid) -> tuple[float, float, float, float, float, float]:
    """把 srctools Solid 的包围盒转成 (x0,x1,y0,y1,z0,z1)。"""
    lo, hi = solid.get_bbox()
    return (float(lo.x), float(hi.x), float(lo.y), float(hi.y), float(lo.z), float(hi.z))


def overlap(a, b) -> tuple[float, float, float]:
    """返回两个轴对齐包围盒的重叠尺寸；仅接触不算重叠。"""
    ox = min(a[1], b[1]) - max(a[0], b[0])
    oy = min(a[3], b[3]) - max(a[2], b[2])
    oz = min(a[5], b[5]) - max(a[4], b[4])
    return (ox, oy, oz)


def main() -> int:
    """执行只读审计并输出 JSON。"""
    raw = VMF_PATH.read_bytes()
    text = raw.decode("utf-8")
    vmf = VMF.parse(VMF_PATH)

    # 行尾审计：正式 VMF 只允许按字节插入，后续补丁必须沿用主导行尾。
    crlf = raw.count(b"\r\n")
    lf_total = raw.count(b"\n")
    lf_only = lf_total - crlf

    # 找到 R249 的 U 台 func_detail：17 个 solid、外轮廓与设计一致。
    u_ent = None
    for ent in vmf.entities:
        if ent["classname"] != "func_detail" or len(ent.solids) != 17:
            continue
        b = ent.get_bbox()
        if (b[0].x, b[0].y, b[0].z) == (1760, 1360, 0) and (b[1].x, b[1].y, b[1].z) == (2080, 1768, 32):
            u_ent = ent
            break
    if u_ent is None:
        raise RuntimeError("找不到 R249 U 台 func_detail")

    # world brush 没有实体归属，标为 world；实体 brush（含 func_detail）另行加入。
    # 不能只遍历 vmf.brushes，否则会漏掉 U 台和道具实体里的 solid。
    all_solids = []
    seen_solids: set[int] = set()
    for s in vmf.brushes:
        if id(s) in seen_solids:
            continue
        seen_solids.add(id(s))
        all_solids.append({
            "classname": "world",
            "targetname": "",
            "bbox": list(bbox_tuple(s)),
            "solid_id": getattr(s, "id", None),
        })
    for ent in vmf.entities:
        cls = ent["classname"]
        target = ent.get("targetname", "")
        for s in ent.solids:
            if id(s) in seen_solids:
                continue
            seen_solids.add(id(s))
            all_solids.append({
                "classname": cls,
                "targetname": target,
                "bbox": list(bbox_tuple(s)),
                "solid_id": getattr(s, "id", None),
            })

    # 候选台阶逐块查重叠；与地面仅在 z0 接触不算重叠。
    # trigger / func_illusionary 不是实体碰撞，不算几何阻挡，单独记录。
    hits = []
    blocking_hits = []
    for name, x0, x1, y0, y1, z0, z1 in CANDIDATES:
        cand = (x0, x1, y0, y1, z0, z1)
        for s in all_solids:
            # 插入后再审计时，候选块自身会被读回；跳过与候选 bbox 完全相同的
            # func_detail，避免把新台阶误报成“自己挡自己”。
            if s["classname"] == "func_detail" and s["bbox"] == [x0, x1, y0, y1, z0, z1]:
                continue
            ox, oy, oz = overlap(cand, s["bbox"])
            if ox > 0.5 and oy > 0.5 and oz > 0.5:
                row = {
                    "candidate": name,
                    "candidate_bbox": list(cand),
                    "existing_classname": s["classname"],
                    "existing_targetname": s.get("targetname", ""),
                    "existing_bbox": s["bbox"],
                    "overlap": [round(ox, 3), round(oy, 3), round(oz, 3)],
                }
                hits.append(row)
                non_solid = (
                    s["classname"].startswith("trigger")
                    or s["classname"] == "func_illusionary"
                )
                if not non_solid:
                    blocking_hits.append(row)


    # 统计候选区域附近现有 solid，便于人工核看是否有道具/触发器挡路。
    nearby = []
    region = (1840, 2000, 1500, 1660, 0, 40)
    for s in all_solids:
        ox, oy, oz = overlap(region, s["bbox"])
        if ox > 0.5 and oy > 0.5 and oz > 0.5:
            nearby.append({"classname": s["classname"], "bbox": s["bbox"]})

    # 候选区域里的 prop 实体（origin 落入区域）；用于确认台阶没有压住草丛/碎石。
    nearby_props = []
    for ent in vmf.entities:
        cls = ent["classname"]
        if not cls.startswith("prop_") or not ent.get("origin"):
            continue
        try:
            ox, oy, oz = (float(v) for v in ent["origin"].split())
        except ValueError:
            continue
        if 1840 <= ox <= 2000 and 1500 <= oy <= 1660 and 0 <= oz <= 40:
            nearby_props.append({
                "classname": cls,
                "targetname": ent.get("targetname", ""),
                "model": ent.get("model", ""),
                "origin": [ox, oy, oz],
            })

    ids = [int(v) for v in re.findall(r'"id"\s+"(\d+)"', text)]
    out = {
        "round": "R266",
        "map": "maze_c2",
        "vmf_path": str(VMF_PATH),
        "vmf_bytes": len(raw),
        "vmf_sha256": sha(raw),
        "line_endings": {"crlf": crlf, "lf_total": lf_total, "lf_only": lf_only},
        "entities": len(vmf.entities),
        "brush_solids_total": len(vmf.brushes),
        "max_id": max(ids) if ids else None,
        "u_entity": {
            "bbox": [1760, 2080, 1360, 1768, 0, 32],
            "solid_count": len(u_ent.solids),
            "solids": [list(bbox_tuple(s)) for s in u_ent.solids],
        },
        "candidates": [{"name": n, "bbox": [x0, x1, y0, y1, z0, z1]} for n, x0, x1, y0, y1, z0, z1 in CANDIDATES],
        "overlap_hits": hits,
        "blocking_hits": blocking_hits,
        "nearby_solids": nearby,
        "nearby_props": nearby_props,
        "pass": len(blocking_hits) == 0,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if not blocking_hits else 2


if __name__ == "__main__":
    raise SystemExit(main())
