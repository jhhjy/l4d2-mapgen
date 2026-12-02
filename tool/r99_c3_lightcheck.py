# -*- coding: utf-8 -*-
"""R99：为 skyscraper_c3 生成同机位开灯/关灯测试 BSP。

机位选在 street_lamp01（455.01 1927.05 386）南侧 423 单位，
看向灯杆与灯下地面；只改 info_player_start，用于截图对照。
"""
from __future__ import annotations

import shutil
from pathlib import Path

from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
SRC = ROOT / "maps" / "campaign" / "skyscraper_c3.bsp"
REPORTS = ROOT / "reports"
CAM_ORIGIN = "455 2350 384"
CAM_ANGLES = "-8 -90 0"


def make(name: str, keep_lights: bool) -> Path:
    dst = REPORTS / name
    shutil.copy2(SRC, dst)
    b = BSP(str(dst))
    start = next(e for e in b.ents.entities if e["classname"] == "info_player_start")
    start["origin"] = CAM_ORIGIN
    start["angles"] = CAM_ANGLES
    if not keep_lights:
        for e in [e for e in b.ents.entities if e["classname"] == "light_dynamic"]:
            b.ents.entities.remove(e)
    b.filename = str(dst)
    b.save()
    check = BSP(str(dst))
    print(name, dst.stat().st_size,
          "ld=", sum(1 for e in check.ents.entities if e["classname"] == "light_dynamic"),
          "start=", next(e for e in check.ents.entities if e["classname"] == "info_player_start")["origin"])
    return dst


if __name__ == "__main__":
    make("r99_c3_5lights.bsp", True)
    make("r99_c3_0lights.bsp", False)
