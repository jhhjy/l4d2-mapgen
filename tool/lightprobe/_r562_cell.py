# -*- coding: utf-8 -*-
"""R562：格内层次的直接量化 —— 四个窗格在旧/新贴图下的 mean/std 对照"""
import sys
import numpy as np
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
from _vtf_io import read, lum
GD = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map"
frames = {"旧 window_glass_lit": "window_glass_lit.vtf", "新 window_glass_lit2": "window_glass_lit2.vtf"}
for tag, f in frames.items():
    rgb, _ = read(GD + "\\" + f)
    l = lum(rgb)
    # 窗棂 22px：取每一格中间 60% 的"纯玻璃"区域，避开框线
    print("\n%s  整体 mean=%.1f std=%.1f" % (tag, l.mean(), l.std()))
    for q, nm in enumerate(("格0 亮房", "格1 百叶", "格2 窗帘", "格3 暗房")):
        y0, x0 = (q // 2) * 256, (q % 2) * 256
        core = l[y0 + 40:y0 + 216, x0 + 40:x0 + 216]      # 格内 60% 芯部
        print("   %s 芯部 mean %5.1f std %5.1f  p10 %3.0f p90 %3.0f"
              % (nm, core.mean(), core.std(), np.percentile(core, 10), np.percentile(core, 90)))
