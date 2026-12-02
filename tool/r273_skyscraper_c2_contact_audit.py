# -*- coding: utf-8 -*-
"""R273：只读审计 skyscraper_c2 屋顶 BOT1 停点附近的 brush 与实体。

目的：
1. BOT1 在 R265 停在 (-2870.51,-179.922,376.031)，不在 z400 检修台；
2. 检查该点与南侧/西侧通道是否有实体 brush、prop 或墙体阻挡；
3. 只读，不写 VMF/BSP/NAV，不改正式地图。
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from srctools import Vec
from srctools.vmf import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "campaign" / "skyscraper_c2.vmf"
BSP_PATH = ROOT / "maps" / "campaign" / "skyscraper_c2.bsp"
NAV_PATH = ROOT / "maps" / "campaign" / "skyscraper_c2.nav"
OUT = ROOT / "reports" / "r273_contact_audit.json"

# 关注区域：从北侧屋顶地面进入检修台的走廊，以及 BOT1 实际停点。
TARGET_POINTS = {
    "bot1_spawn": (-2920.0, -210.0, 376.0),
    "bot2_spawn": (-2950.0, -180.0, 376.0),
    "bot3_spawn": (-2980.0, -200.0, 376.0),
    "bot1_final": (-2870.51, -179.922, 376.031),
    "deck_center": (-3095.0, -290.0, 400.0),
}
CORRIDOR = (-3165.0, -2815.0, -345.0, -145.0, 350.0, 490.0)


def sha(path: Path) -> str:
    """返回大写 SHA256；文件不存在返回空串。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper() if path.exists() else ""


def intersects(bb_min: Vec, bb_max: Vec, box) -> bool:
    """判断轴对齐包围盒是否与关注走廊相交。"""
    x0, x1, y0, y1, z0, z1 = box
    return not (bb_min.x > x1 or bb_max.x < x0 or bb_min.y > y1 or bb_max.y < y0
                or bb_min.z > z1 or bb_max.z < z0)


def contains(bb_min: Vec, bb_max: Vec, p: Vec, pad: float = 0.5) -> bool:
    """判断点是否落在包围盒内，允许少量数值容差。"""
    return (bb_min.x - pad <= p.x <= bb_max.x + pad
            and bb_min.y - pad <= p.y <= bb_max.y + pad
            and bb_min.z - pad <= p.z <= bb_max.z + pad)


def main() -> int:
    """输出关注走廊内的 brush 与实体清单。"""
    vmf = VMF.parse(VMF_PATH)
    solids = [("world", b) for b in vmf.brushes]
    for ent in vmf.entities:
        for solid in ent.solids:
            solids.append((str(ent.get("classname", "?")), solid))

    near_solids = []
    for owner, br in solids:
        mn, mx = br.get_bbox()
        if not intersects(mn, mx, CORRIDOR):
            continue
        size = mx - mn
        # 排除覆盖全图的大世界刷，只留局部几何。
        if max(size.x, size.y) > 1800:
            continue
        mats = sorted({side.mat for side in br.sides})
        hit_points = [name for name, xyz in TARGET_POINTS.items()
                      if contains(mn, mx, Vec(*xyz))]
        near_solids.append({
            "owner": owner,
            "id": str(br.id),
            "bbox_min": [round(mn.x, 2), round(mn.y, 2), round(mn.z, 2)],
            "bbox_max": [round(mx.x, 2), round(mx.y, 2), round(mx.z, 2)],
            "size": [round(size.x, 2), round(size.y, 2), round(size.z, 2)],
            "materials": mats,
            "contains_points": hit_points,
        })

    near_entities = []
    for ent in vmf.entities:
        origin_text = ent.get("origin")
        if not origin_text:
            continue
        try:
            origin = Vec.from_str(origin_text)
        except Exception:
            continue
        # 关注走廊加一点半径；忽略地图外和天空实体。
        if not (CORRIDOR[0] - 64 <= origin.x <= CORRIDOR[1] + 64
                and CORRIDOR[2] - 64 <= origin.y <= CORRIDOR[3] + 64
                and CORRIDOR[4] - 64 <= origin.z <= CORRIDOR[5] + 64):
            continue
        info = {k: str(ent.get(k, "")) for k in
                ("classname", "targetname", "model", "angles", "solid", "id") if ent.get(k) is not None}
        info["origin"] = [round(origin.x, 2), round(origin.y, 2), round(origin.z, 2)]
        near_entities.append(info)

    # 解析 NAV 头只用于核对当前基线，不做任何写入。
    nav_header = {}
    if NAV_PATH.exists():
        raw = NAV_PATH.read_bytes()
        nav_header = {
            "bytes": len(raw),
            "magic": f"0x{int.from_bytes(raw[0:4], 'little'):08X}",
            "version": int.from_bytes(raw[4:6], "little"),
            "subversion": int.from_bytes(raw[6:8], "little"),
            "bsp_size": int.from_bytes(raw[12:16], "little"),
        }

    result = {
        "vmf_bytes": VMF_PATH.stat().st_size,
        "vmf_sha256": sha(VMF_PATH),
        "bsp_bytes": BSP_PATH.stat().st_size,
        "bsp_sha256": sha(BSP_PATH),
        "nav_bytes": NAV_PATH.stat().st_size if NAV_PATH.exists() else 0,
        "nav_sha256": sha(NAV_PATH),
        "nav_header": nav_header,
        "target_points": {k: list(v) for k, v in TARGET_POINTS.items()},
        "corridor_box": list(CORRIDOR),
        "near_solids": near_solids,
        "near_entities": near_entities,
        "near_solids_count": len(near_solids),
        "near_entities_count": len(near_entities),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
