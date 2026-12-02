# -*- coding: utf-8 -*-
"""R220b：给 island_c2 出生浴室加一盏真实吸顶灯。

落点已用 VMF 射线确认：出生点上方 400×400 木顶板，底面 z=1376，
朝下法线、材质 island_wood，不是天空。只写 BSP entity lump，不重编。
"""
from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path

from srctools.bsp import BSP as BSPFile
from srctools.vmf import Entity

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP_PATH = ROOT / "maps" / "campaign" / "island_c2.bsp"


def main() -> None:
    """追加灯组，重复执行时跳过。"""
    bsp = BSPFile(BSP_PATH)
    vmf = bsp.ents
    if any(e.get("targetname") == "r220_island_spawn_light" for e in vmf.entities):
        print("SKIP: island spawn light 已存在")
        return
    ids = [int(e["id"]) for e in vmf.entities if str(e["id"]).isdigit()]
    base = max(ids) + 10 if ids else 9000
    # 吸顶灯：原点贴木顶底面 1376，向下 2 单位
    vmf.entities.append(Entity(vmf, {
        "id": str(base),
        "classname": "prop_dynamic",
        "targetname": "r220_island_spawn_light",
        "model": "models/props_urban/ceiling_light001.mdl",
        "origin": "-2318.26 -2374.84 1374.0",
        "angles": "0 0 0",
        "solid": "0",
        "skin": "0",
        "fadedist": "1600",
    }))
    # 动态光：照亮浴室地面和四壁，不烘焙
    vmf.entities.append(Entity(vmf, {
        "id": str(base + 1),
        "classname": "light_dynamic",
        "targetname": "r220_island_spawn_light_dyn",
        "origin": "-2318.26 -2374.84 1366.0",
        "angles": "0 0 0",
        "pitch": "-90",
        "_light": "255 238 214 210",
        "_distance": "260",
        "brightness": "2.4",
        "spotlight_radius": "80",
        "style": "0",
    }))
    bak = BSP_PATH.with_suffix(".bsp.bak-r220b-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    shutil.copy2(BSP_PATH, bak)
    bsp.save(BSP_PATH)
    print(f"OK bytes={BSP_PATH.stat().st_size} backup={bak.name}")


if __name__ == "__main__":
    main()
