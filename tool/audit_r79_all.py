# -*- coding: utf-8 -*-
"""第79轮：15 图阴影/曝光/BSP 一致性审计。"""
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
BUILD = json.loads((ROOT / "reports" / "compile_test" / "r79_build" / "r79_build.json").read_text(encoding="utf-8"))
EXPECTED = {r["map"]: r for r in BUILD}
NAMES = list(EXPECTED)

NAMES_MAP = {
    "skyscraper": "map_tonemap",
    "metro": "map_tonemap",
    "maze": "r64_tonemap",
    "island": "r64_tonemap",
    "wheat": "tonemap_global",
}


def theme(name: str) -> str:
    return name.split("_")[0]


def src(name: str, ext: str) -> Path:
    p = CAMPAIGN / f"{name}{ext}"
    return p if p.exists() else MAPS / f"{name}{ext}"


def exposure_outputs(vmf: VMF):
    vals = {}
    for ent in vmf.entities:
        if ent["classname"] != "logic_auto":
            continue
        for out in getattr(ent, "outputs", []):
            if out.input in (
                "SetAutoExposureMin", "SetAutoExposureMax", "SetTonemapRate",
                "SetTonemapPercentBrightPixels",
            ):
                key = {
                    "SetAutoExposureMin": "min",
                    "SetAutoExposureMax": "max",
                    "SetTonemapRate": "rate",
                    "SetTonemapPercentBrightPixels": "bright",
                }[out.input]
                vals[key] = out.params
    return vals


rows = []
for name in NAMES:
    vmf = VMF.parse(src(name, ".vmf"))
    vb = BSP(src(name, ".bsp"))
    gb = BSP(GAME / f"{name}.bsp")
    shadows_vmf = sum(1 for e in vmf.entities if e["classname"] == "shadow_control")
    shadows_bsp = sum(1 for e in vb.ents.entities if e["classname"] == "shadow_control")
    shadows_game = sum(1 for e in gb.ents.entities if e["classname"] == "shadow_control")
    hdr = len(vb.lumps[BSP_LUMPS.LIGHTING_HDR].data)
    vis = len(vb.lumps[BSP_LUMPS.VISIBILITY].data)
    same = hashlib.sha256(src(name, ".bsp").read_bytes()).digest() == hashlib.sha256((GAME / f"{name}.bsp").read_bytes()).digest()
    actual = exposure_outputs(vmf)
    expected = EXPECTED[name]["exposure_after"]
    rows.append({
        "map": name, "theme": theme(name),
        "shadow_vmf": shadows_vmf, "shadow_bsp": shadows_bsp, "shadow_game": shadows_game,
        "hdr_len": hdr, "vis_len": vis, "same_file": same,
        "exposure": actual,
        "exposure_expected": expected,
        "size": src(name, ".bsp").stat().st_size,
        "shadow_params": [dict(e) for e in vb.ents.entities if e["classname"] == "shadow_control"],
    })
    print(
        name, "shadow", shadows_vmf, shadows_bsp, shadows_game,
        "exposure", actual, "hdr", hdr, "pvs", vis, "same", same,
        flush=True,
    )

summary = {
    "round": 79,
    "all_shadow": all(r["shadow_vmf"] == r["shadow_bsp"] == r["shadow_game"] == 1 for r in rows),
    "all_hdr": all(r["hdr_len"] > 0 for r in rows),
    "all_pvs": all(r["vis_len"] > 0 for r in rows),
    "all_same": all(r["same_file"] for r in rows),
    "all_exposure": all(r["exposure"] == r["exposure_expected"] for r in rows),
    "total_bsp": sum(r["size"] for r in rows),
    "maps": rows,
}
(ROOT / "reports" / "compile_test" / "r79_audit.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
)
print("SUMMARY", {k: summary[k] for k in ("all_shadow", "all_hdr", "all_pvs", "all_same", "all_exposure", "total_bsp")})
