# -*- coding: utf-8 -*-
"""第64轮前置盘点：15 图曝光/雾/实体/静态道具。只读，不改文件。"""
from __future__ import annotations

import json
from pathlib import Path

from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAMPAIGN = ROOT / "maps" / "campaign"


def bsp_path(name):
    p = CAMPAIGN / f"{name}.bsp"
    return p if p.exists() else ROOT / "maps" / f"{name}.bsp"

MAPS = [
    "skyscraper_c1", "skyscraper_c2", "skyscraper_c3",
    "metro_c1", "metro_c2", "metro_c3",
    "maze_alone", "maze_c2", "maze_c3",
    "island_c1", "island_c2", "island_c3",
    "wheat_c1", "wheat_c2", "wheat_c3",
]

rows = []
for name in MAPS:
    p = bsp_path(name)
    bsp = BSP(p)
    ents = list(bsp.ents.entities)
    tonemaps = []
    fogs = []
    logic = []
    for e in ents:
        cn = str(e.get("classname", ""))
        if cn == "env_tonemap_controller":
            outs = [(k, v) for k, v in e.items() if k.startswith("On")]
            tonemaps.append({"target": str(e.get("targetname", "")), "outs": outs})
        elif cn == "env_fog_controller":
            fogs.append({k: str(e.get(k, "")) for k in
                         ("fogcolor", "fogcolor2", "fogstart", "fogend", "fogmaxdensity", "farz")})
        elif cn == "logic_auto":
            outs = [(k, v) for k, v in e.items() if k.startswith("On")]
            logic.append(outs)
    rows.append({
        "map": name,
        "bsp_mb": round(p.stat().st_size / 1024 / 1024, 2),
        "ents": len(ents),
        "static_props": len(bsp.props),
        "wheat": sum(1 for x in bsp.props if "wheat_field" in x.model),
        "weed_static": sum(1 for x in bsp.props if "weed_" in x.model),
        "tonemaps": tonemaps,
        "fog": fogs[:2],
        "logic_auto": len(logic),
    })

print(json.dumps(rows, ensure_ascii=False, indent=1))
out = ROOT / "reports" / "r64_audit.json"
out.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
print("wrote", out)
