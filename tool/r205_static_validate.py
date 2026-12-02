# -*- coding: utf-8 -*-
"""R205 可复核数据：BSP/NAV/VMF/route、20 个静态件、包、巡检、BOT。只读。"""
from __future__ import annotations

import hashlib
import json
import re
import struct
from pathlib import Path

from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
REPORTS = ROOT / "reports"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
OUT = REPORTS / "r205_static_validate.json"


def sha(path: Path) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> None:
    bsp_path = MAPS / "maze_alone.bsp"
    nav_path = MAPS / "maze_alone.nav"
    vmf_path = MAPS / "maze_alone.vmf"
    route_path = MAPS / "maze_alone.route.json"

    bsp = BSP(bsp_path)
    props = [
        {"model": p.model, "origin": [round(p.origin.x), round(p.origin.y), round(p.origin.z)]}
        for p in bsp.props
    ]

    # NAV v16 头：magic/version/subversion/reserved/bsp_size
    nav = nav_path.read_bytes()
    magic, version, subversion, reserved, nav_bsp_size = struct.unpack_from("<IHHII", nav, 0)
    assert magic == 0xFEEDFACE and version == 16

    route = json.loads(route_path.read_text(encoding="utf-8"))
    bounds = route.get("vertical", {}).get("bounds") or route.get("bounds")
    # 台板 bounds 兼容不同字段层级；只用于标记静态件是否落在台板平面内。
    deck_bounds = [2048, 1536, 2560, 2304, 96]

    side_props = [p for p in props if p["origin"][2] == 0]
    deck_props = [p for p in props if p["origin"][2] == 96]

    audit = json.loads((REPORTS / "R205_allmaps_audit.json").read_text(encoding="utf-8"))
    repack = json.loads((REPORTS / "r205_repack_audit.json").read_text(encoding="utf-8"))
    bot_log = (REPORTS / "r205_pack_bot.log").read_text(encoding="utf-8", errors="ignore")
    bot_names = re.findall(r'#\s+\d+\s+"(Ellis|Rochelle|Coach)"\s+BOT active', bot_log)

    data = {
        "round": "R205",
        "map": "maze_alone",
        "bsp": {
            "bytes": bsp_path.stat().st_size,
            "sha256": sha(bsp_path),
            "entities": len(bsp.ents.entities),
            "static_props": len(props),
            "pvs": len(bsp.lumps[BSP_LUMPS.VISIBILITY].data),
            "hdr": len(bsp.lumps[BSP_LUMPS.LIGHTING_HDR].data),
            "models": sorted({p["model"] for p in props}),
        },
        "nav": {
            "bytes": nav_path.stat().st_size,
            "sha256": sha(nav_path),
            "version": f"{version}.{subversion}",
            "header_bsp_size": nav_bsp_size,
            "header_match": nav_bsp_size == bsp_path.stat().st_size,
        },
        "vmf": {"bytes": vmf_path.stat().st_size, "sha256": sha(vmf_path)},
        "route": {
            "bytes": route_path.stat().st_size,
            "sha256": sha(route_path),
            "path_cells": len(route.get("path", [])),
            "deck_bounds": deck_bounds,
        },
        "props": {
            "side": side_props,
            "deck": deck_props,
            "side_count": len(side_props),
            "deck_count": len(deck_props),
            "side_inside_deck_xy": [
                p for p in side_props
                if deck_bounds[0] <= p["origin"][0] <= deck_bounds[2]
                and deck_bounds[1] <= p["origin"][1] <= deck_bounds[3]
            ],
        },
        "packs": repack["packs"],
        "audit": {"passed": audit["passed"], "total": audit["total"], "all_pass": audit["all_pass"]},
        "bot": {
            "active_names": sorted(bot_names),
            "active_count": len(set(bot_names)),
            "final_vpk_45s": "reports/r205_pack_45s.png",
            "final_vpk_90s": "reports/r205_pack_90s.png",
        },
        "screenshots": {
            "side_hydrant": "reports/r205_static_hydrant_west.png",
            "deck_45s": "reports/r205_pack_45s.png",
            "deck_90s": "reports/r205_pack_90s.png",
        },
        "logs": {
            "build": "reports/r205_build_static.log",
            "nav1": "reports/r205_nav_generate.log",
            "nav2": "reports/r205_nav_generate2.log",
            "vvis": "reports/r205_vvis_fast.log",
            "nav_patch": "reports/r205_nav_patch.log",
            "repack": "reports/r205_repack.log",
            "audit": "reports/r205_allmaps_audit_run.log",
            "bot": "reports/r205_pack_bot.log",
        },
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"bsp": data["bsp"], "nav": data["nav"], "props": data["props"]}, ensure_ascii=False, indent=2))
    print(f"JSON={OUT}")


if __name__ == "__main__":
    main()
