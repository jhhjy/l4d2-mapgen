# -*- coding: utf-8 -*-
"""R239：检查 wheat_c3 新 BSP 的实体脚本、降雨实体与静态道具数量。"""
from __future__ import annotations

from pathlib import Path

from srctools.bsp import BSP

BSP_PATH = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\wheat_c3.bsp")
b = BSP(BSP_PATH)
ents = b.ents.export()
print("BSP_BYTES", BSP_PATH.stat().st_size)
print("ENT_BYTES", len(ents))
print("NEW_REF", ents.count("r88_weather_wheat_c3"))
print("OLD_REF", ents.count('"vscripts" "r88_weather"'))
print("RAIN", ents.count("func_precipitation"))
print("CLASSNAME", ents.count('"classname"'))
print("STATIC_PROPS", len(b.props))
