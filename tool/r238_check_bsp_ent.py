# -*- coding: utf-8 -*-
"""检视 BSP entity 中的天气脚本与相机。"""
from pathlib import Path
from srctools.bsp import BSP

BSP_PATH = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\wheat_c1.bsp")
b = BSP(BSP_PATH)
s = b.ents.export()
print("new", s.count("r88_weather_wheat_c1"))
print("old", s.count('"vscripts" "r88_weather"'))
print("cam", s.count("r238_cam"))
idx = s.find("r238_cam")
print(s[max(0, idx - 500):idx + 500])
