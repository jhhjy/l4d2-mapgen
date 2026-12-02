# -*- coding: utf-8 -*-
"""R192：在主线 128 高台板西侧护栏内加一组检修堆料（木托盘 + 纸箱）。

只追加两个 prop_dynamic_override 实体，不改 brush、不改路线、不改 NAV。
BSP 与源 VMF 同步写入，保证后续重编译不会丢。

坐标依据：
  台板 bounds = [2048,1536,2560,2304,128]
  西侧护栏 x=2048..2056
  托盘 68.1 x 78.8 x 11.8，原点 z=132（与地面托盘 o4 的沉降习惯一致）
  纸箱 39.4 x 45.2 x 27.2，底面对齐托盘顶面 z≈137.6，原点 z=151.7
"""
from __future__ import annotations

import hashlib
import shutil
from datetime import datetime
from pathlib import Path

from srctools import vmf
from srctools.bsp import BSP
from srctools.vmf import Entity

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP_PATH = ROOT / "maps" / "maze_route_shape.bsp"
VMF_PATH = ROOT / "maps" / "maze_route_shape.vmf"
GAME_BSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\maze_route_shape.bsp")
BACKUP = Path(r"D:\L4D2_Work\r192_maze_route_shape_before_deck_staging")

# 两个实体：托盘靠西护栏，纸箱压在托盘上；不再加第三个物件，避免变成杂物堆。
PROPS = [
    {
        "targetname": "r192_deck_pallet",
        "classname": "prop_dynamic_override",
        "model": "models/props_junk/wood_pallet001a.mdl",
        "origin": "2092 1935 132",
        "angles": "0 0 0",
        "solid": "6",
        "skin": "0",
    },
    {
        "targetname": "r192_deck_box",
        "classname": "prop_dynamic_override",
        "model": "models/props_junk/cardboard_box04.mdl",
        "origin": "2092 1935 151.7",
        "angles": "0 12 0",
        "solid": "6",
        "skin": "0",
    },
]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


def main() -> int:
    BACKUP.mkdir(parents=True, exist_ok=True)
    for src in (BSP_PATH, VMF_PATH, GAME_BSP):
        if src.exists():
            shutil.copy2(src, BACKUP / src.name)

    # 1) BSP entity lump：直接追加，不重编译，保留 lightmap/PVS/NAV
    bsp = BSP(BSP_PATH)
    ents = bsp.ents
    names = {e["targetname"] for e in ents.entities if e["targetname"]}
    ids = [int(e["id"]) for e in ents.entities if e["id"].isdigit()]
    base = max(ids) + 10 if ids else 9000
    added = 0
    for i, p in enumerate(PROPS):
        if p["targetname"] in names:
            continue
        ents.entities.append(Entity(ents, {"id": str(base + i), **p}))
        added += 1
    bsp.save(BSP_PATH)
    print(f"BSP_ADDED={added}")

    # 2) 源 VMF：同步追加实体，供未来重编译
    v = vmf.VMF.parse(VMF_PATH)
    v_names = {e["targetname"] for e in v.entities if e["targetname"]}
    v_ids = [int(e["id"]) for e in v.entities if e["id"].isdigit()]
    v_base = max(v_ids) + 10 if v_ids else 9000
    v_added = 0
    for i, p in enumerate(PROPS):
        if p["targetname"] in v_names:
            continue
        v.entities.append(Entity(v, {"id": str(v_base + i), **p}))
        v_added += 1
    with VMF_PATH.open("w", encoding="utf-8") as fh:
        v.export(fh)
    print(f"VMF_ADDED={v_added}")

    shutil.copyfile(BSP_PATH, GAME_BSP)
    print(f"BSP={BSP_PATH.stat().st_size} {sha(BSP_PATH)}")
    print(f"VMF={VMF_PATH.stat().st_size} {sha(VMF_PATH)}")
    print(f"GAME_SAME={sha(GAME_BSP) == sha(BSP_PATH)}")
    print(f"BACKUP={BACKUP} {datetime.now():%Y%m%d-%H%M%S}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
