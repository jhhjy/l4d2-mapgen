# -*- coding: utf-8 -*-
"""第78轮：15 图道具/贴花/蒸汽/光照一致性审计。"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from srctools import VMF
from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
CAMPAIGN = MAPS / "campaign"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps")
BUILD = json.loads((ROOT / "reports" / "compile_test" / "r78_build.json").read_text(encoding="utf-8"))
EXPECTED = {row["map"]: row for row in BUILD}
NAMES = list(EXPECTED)

QUALITY_FLAGS = {
    "skyscraper": ["-StaticPropLighting", "-StaticPropPolys", "-final"],
    "metro": ["-StaticPropLighting", "-StaticPropPolys", "-final"],
    "maze": ["-StaticPropLighting", "-StaticPropPolys", "-final"],
    "island": ["-final"],
    "wheat": ["-final"],
}


def theme(name: str) -> str:
    return name.split("_")[0]


def vmf_path(name):
    p = CAMPAIGN / f"{name}.vmf"
    return p if p.exists() else MAPS / f"{name}.vmf"


def bsp_path(name):
    p = CAMPAIGN / f"{name}.bsp"
    return p if p.exists() else MAPS / f"{name}.bsp"


rows = []
for name in NAMES:
    vmf = VMF.parse(vmf_path(name))
    src = bsp_path(name)
    game = GAME / f"{name}.bsp"
    bsp = BSP(src)
    props_vmf = sum(1 for e in vmf.entities if e["classname"].casefold() == "prop_static")
    decals_vmf = sum(1 for e in vmf.entities if e["classname"].casefold() == "infodecal")
    steam_vmf = sum(1 for e in vmf.entities if e["classname"].casefold() == "env_steam")
    props_bsp = len(bsp.props)
    props_game = len(BSP(game).props)
    hdr = len(bsp.lumps[BSP_LUMPS.LIGHTING_HDR].data)
    vis = len(bsp.lumps[BSP_LUMPS.VISIBILITY].data)
    same = hashlib.sha256(src.read_bytes()).digest() == hashlib.sha256(game.read_bytes()).digest()
    rows.append({
        "map": name,
        "theme": theme(name),
        "vmf_props": props_vmf,
        "bsp_props": props_bsp,
        "game_props": props_game,
        "expected": EXPECTED[name]["new_props"],
        "added_props": EXPECTED[name]["added_props"],
        "decals": decals_vmf,
        "added_decals": EXPECTED[name]["added_decals"],
        "steam": steam_vmf,
        "added_steam": EXPECTED[name]["added_steam"],
        "hdr_len": hdr,
        "vis_len": vis,
        "same_file": same,
        "vrad_flags": QUALITY_FLAGS[theme(name)],
        "size": src.stat().st_size,
    })
    print(
        name, "props", props_vmf, props_bsp, props_game,
        "decals", decals_vmf, "steam", steam_vmf,
        "hdr", hdr, "pvs", vis, "same", same,
        flush=True,
    )

summary = {
    "round": 78,
    "total_props": sum(r["bsp_props"] for r in rows),
    "total_decals": sum(r["decals"] for r in rows),
    "total_steam": sum(r["steam"] for r in rows),
    "all_counts": all(
        r["vmf_props"] == r["expected"] == r["bsp_props"] == r["game_props"]
        for r in rows
    ),
    "all_hdr": all(r["hdr_len"] > 0 for r in rows),
    "all_pvs": all(r["vis_len"] > 0 for r in rows),
    "all_same": all(r["same_file"] for r in rows),
    "maps": rows,
}
(ROOT / "reports" / "compile_test" / "r78_audit.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
)
print("SUMMARY", {k: summary[k] for k in ("total_props", "total_decals", "total_steam", "all_counts", "all_hdr", "all_pvs", "all_same")})
