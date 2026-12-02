# -*- coding: utf-8 -*-
"""R253：maze_alone 走道/楼梯/出生点只读盘点。

只读 VMF/BSP/NAV，不写回正式地图；用于给 BOT 回归选准确的测试坐标。
"""
from __future__ import annotations

import json
import struct
from pathlib import Path
from srctools import vmf
from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_alone.vmf"
BSP_PATH = ROOT / "maps" / "maze_alone.bsp"
NAV_PATH = ROOT / "maps" / "maze_alone.nav"
OUT = ROOT / "reports" / "r253_maze_alone_geometry.json"

# 走道区域，沿用 R241 的包围盒。
REGION = (2060.0, 1480.0, -10.0, 2200.0, 2080.0, 320.0)


def bbox_dict(bb) -> list[float]:
    """把 (Vector, Vector) 包围盒转成 JSON 可写列表。"""
    mn, mx = bb
    return [round(v, 2) for v in (mn.x, mn.y, mn.z, mx.x, mx.y, mx.z)]


def main() -> int:
    doc = vmf.VMF.parse(VMF_PATH)

    # 1) 玩家出生点：BOT 的 sb_add 会用真实出生点，必须先记录。
    starts = []
    for ent in doc.entities:
        if ent["classname"] != "info_player_start":
            continue
        starts.append({
            "id": ent["id"],
            "origin": [round(float(x), 2) for x in ent["origin"].split()],
            "angles": [round(float(x), 2) for x in ent.get("angles", "0 0 0").split()],
            "targetname": ent.get("targetname", ""),
        })

    # 2) 走道区域 brush：按材质分组，找踏板/踏步/栏杆/立柱的实际高度。
    brushes = []
    for brush in doc.brushes:
        bb = brush.get_bbox()
        mn, mx = bb
        if not (REGION[0] <= mn.x and REGION[1] <= mn.y and REGION[2] <= mn.z
                and mx.x <= REGION[3] and mx.y <= REGION[4] and mx.z <= REGION[5]):
            continue
        mats = sorted({str(side.mat) for side in brush.sides})
        brushes.append({
            "id": brush.id,
            "bbox": bbox_dict(bb),
            "materials": mats,
        })

    # 3) 走步板/踏步的顶面高度列表，便于确定楼梯脚和顶端坐标。
    walk_surfaces = sorted(
        ((r["bbox"][2], r["bbox"][5], r["bbox"][0], r["bbox"][3], r["bbox"][1], r["bbox"][4])
         for r in brushes if "metal/metalfloor001a" in r["materials"]),
        key=lambda x: (x[1], x[4], x[0]),
    )

    # 4) NAV v16 头部：magic/version/bsp_size，判断是否与当前 BSP 同大小。
    nav = NAV_PATH.read_bytes()
    magic, version, bsp_size, crc = struct.unpack_from("<IIII", nav, 0)
    nav_head = {
        "magic": f"0x{magic:08X}",
        "version": version / 16.0,
        "bsp_size": bsp_size,
        "crc": f"0x{crc:08X}",
        "nav_bytes": len(nav),
    }

    # 5) BSP 实体/静态道具数量，确认当前版本。
    bsp = BSP(BSP_PATH)
    ents = list(bsp.ents.entities)
    bsp_info = {
        "bsp_bytes": BSP_PATH.stat().st_size,
        "entities": len(ents),
        "worldspawn_origin": next((e.get("origin", "") for e in ents if e["classname"] == "worldspawn"), ""),
        "logic_scripts": [e.get("vscripts") for e in ents if e["classname"] == "logic_script"],
        "player_starts": sum(1 for e in ents if e["classname"] == "info_player_start"),
    }

    result = {
        "map": "maze_alone",
        "vmf": str(VMF_PATH),
        "starts": starts,
        "region": REGION,
        "region_brush_count": len(brushes),
        "walk_surfaces_z_top": [round(x[1], 2) for x in walk_surfaces],
        "walk_surfaces": [
            {"z_bottom": round(x[0], 2), "z_top": round(x[1], 2),
             "x": [round(x[2], 2), round(x[3], 2)], "y": [round(x[4], 2), round(x[5], 2)]}
            for x in walk_surfaces
        ],
        "brushes": brushes,
        "nav_head": nav_head,
        "bsp": bsp_info,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "starts": starts,
        "nav_head": nav_head,
        "bsp": bsp_info,
        "walk_z_tops": sorted({round(x[1], 1) for x in walk_surfaces}),
        "region_brushes": len(brushes),
    }, ensure_ascii=False, indent=2))
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
