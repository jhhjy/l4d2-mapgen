# -*- coding: utf-8 -*-
"""R89：metro_c3 低位补光，提亮地面暗部，不动主光避免过曝。"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from srctools.bsp import BSP
from srctools import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BSP_PATH = ROOT / "maps" / "campaign" / "metro_c3.bsp"
VMF_PATH = ROOT / "maps" / "campaign" / "metro_c3.vmf"
BACKUP = ROOT / "maps" / "r89_metro_before_fill"

FILLS = [
    ("r89_metro_fill_a", (-1150, -2150, -680), "210 225 245 255", 800, 2),
    ("r89_metro_fill_b", (-450, -2150, -680), "210 225 245 255", 800, 2),
    ("r89_metro_fill_c", (-1500, -1900, -680), "210 225 245 255", 750, 1),
    ("r89_metro_fill_d", (-250, -1900, -680), "210 225 245 255", 750, 1),
]


def add_to_vmf(vmf: VMF, name: str, pos, color: str, dist: int, bright: int) -> None:
    for e in list(vmf.entities):
        if e.get("targetname") == name:
            vmf.entities.remove(e)
    vmf.create_ent(
        "light_dynamic", targetname=name,
        origin=f"{pos[0]} {pos[1]} {pos[2]}",
        _light=color, distance=str(dist), brightness=str(bright),
        lightworld="1", style="0",
    )


def main() -> None:
    BACKUP.mkdir(parents=True, exist_ok=True)
    for p in (BSP_PATH, VMF_PATH):
        shutil.copy2(p, BACKUP / p.name)

    bsp = BSP(str(BSP_PATH))
    for name, pos, color, dist, bright in FILLS:
        for e in list(bsp.ents.entities):
            if e.get("targetname") == name:
                bsp.ents.entities.remove(e)
        bsp.ents.create_ent(
            "light_dynamic", targetname=name,
            origin=f"{pos[0]} {pos[1]} {pos[2]}",
            _light=color, distance=str(dist), brightness=str(bright),
            lightworld="1", style="0",
        )
    bsp.save(str(BSP_PATH))
    shutil.copy2(BSP_PATH, GAME / "maps" / "metro_c3.bsp")

    vmf = VMF.parse(VMF_PATH)
    for name, pos, color, dist, bright in FILLS:
        add_to_vmf(vmf, name, pos, color, dist, bright)
    VMF_PATH.write_text(vmf.export(inc_version=False), encoding="cp1251")

    info = {
        "bsp": BSP_PATH.stat().st_size,
        "entities": len(bsp.ents.entities),
        "light_dynamic": sum(1 for e in bsp.ents.entities if e["classname"] == "light_dynamic"),
        "fills": [f[0] for f in FILLS],
    }
    (ROOT / "reports" / "compile_test" / "r89_metro_fill.json").parent.mkdir(parents=True, exist_ok=True)
    (ROOT / "reports" / "compile_test" / "r89_metro_fill.json").write_text(
        json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(info, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
