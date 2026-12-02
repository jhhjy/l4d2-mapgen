# -*- coding: utf-8 -*-
"""R99b：用 point_viewcontrol 固定街面机位，分别生成开灯/关灯测试 BSP。

相机放在 street_lamp01（455.01 1927.05 386）南侧 273 单位，
朝北看灯杆和灯下地面；玩家出生点保持原图不动。
"""
from __future__ import annotations

import shutil
from pathlib import Path

from srctools import Entity, Output
from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
SRC = ROOT / "maps" / "campaign" / "skyscraper_c3.bsp"
REPORTS = ROOT / "reports"
CAM_ORIGIN = "455 2200 442"
CAM_ANGLES = "-8 -90 0"


def make(name: str, keep_lights: bool) -> Path:
    dst = REPORTS / name
    shutil.copy2(SRC, dst)
    b = BSP(str(dst))
    if not keep_lights:
        for e in [e for e in b.ents.entities if e["classname"] == "light_dynamic"]:
            b.ents.entities.remove(e)
    view = Entity(b.ents, keys={
        "classname": "point_viewcontrol",
        "targetname": "r99_cam",
        "origin": CAM_ORIGIN,
        "angles": CAM_ANGLES,
        "spawnflags": "0",
    })
    auto = Entity(b.ents, keys={"classname": "logic_auto", "origin": "0 0 0"},
                  outputs=[Output("OnMapSpawn", view, "Enable", "", 0.0)])
    b.ents.entities.append(view)
    b.ents.entities.append(auto)
    b.filename = str(dst)
    b.save()
    check = BSP(str(dst))
    print(name, dst.stat().st_size,
          "ld=", sum(1 for e in check.ents.entities if e["classname"] == "light_dynamic"),
          "view=", sum(1 for e in check.ents.entities if e["classname"] == "point_viewcontrol"))
    return dst


if __name__ == "__main__":
    make("r99b_c3_5lights.bsp", True)
    make("r99b_c3_0lights.bsp", False)
