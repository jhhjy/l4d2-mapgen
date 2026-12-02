# -*- coding: utf-8 -*-
"""第77轮：15 图天气/道具/安装一致性审计。"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from srctools.bsp import BSP, BSP_LUMPS
from srctools import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
CAMPAIGN = MAPS / "campaign"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps")
BUILD = json.loads((ROOT / "reports" / "compile_test" / "r77_build.json").read_text(encoding="utf-8"))
EXPECTED = {row["map"]: row for row in BUILD}
NAMES = list(EXPECTED)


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
    props_bsp = len(bsp.props)
    props_game = len(BSP(game).props)
    hdr = len(bsp.lumps[BSP_LUMPS.LIGHTING_HDR].data)
    vis = len(bsp.lumps[BSP_LUMPS.VISIBILITY].data)
    same = hashlib.sha256(src.read_bytes()).digest() == hashlib.sha256(game.read_bytes()).digest()
    weather = {}
    for ent in vmf.entities:
        cls = ent["classname"].casefold()
        if cls == "light_environment":
            weather["light"] = ent["_light", ""]
            weather["ambient"] = ent["_ambient", ""]
        elif cls == "env_fog_controller":
            weather["fog"] = ent["fogcolor", ""]
            weather["fogstart"] = ent["fogstart", ""]
            weather["fogend"] = ent["fogend", ""]
        elif cls == "env_sun":
            weather["sun"] = ent["suncolor", ""]
    rows.append({
        "map": name,
        "theme": EXPECTED[name]["theme"],
        "vmf_props": props_vmf,
        "bsp_props": props_bsp,
        "game_props": props_game,
        "expected": EXPECTED[name]["new_props"],
        "hdr_len": hdr,
        "vis_len": vis,
        "same_file": same,
        "weather": weather,
    })
    print(name, props_vmf, props_bsp, props_game, "hdr", hdr, "pvs", vis, "same", same, weather)

summary = {
    "round": 77,
    "total_props": sum(r["bsp_props"] for r in rows),
    "all_counts": all(r["vmf_props"] == r["expected"] == r["bsp_props"] == r["game_props"] for r in rows),
    "all_hdr": all(r["hdr_len"] > 0 for r in rows),
    "all_pvs": all(r["vis_len"] > 0 for r in rows),
    "all_same": all(r["same_file"] for r in rows),
    "maps": rows,
}
(ROOT / "reports" / "compile_test" / "r77_audit.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
)
print("SUMMARY", {k: summary[k] for k in ("total_props", "all_counts", "all_hdr", "all_pvs", "all_same")})
