# -*- coding: utf-8 -*-
"""R562-1 回读：从**游戏目录已安装**的 vtf 读像素，按 696 面真实 UV 采样算窗区 mean/std。"""
import sys
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import _r562_proxy as P
from _vtf_io import probe, read, lum
GD = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map"
for tag, f in (("pin34 口径 window_glass_lit ", "window_glass_lit.vtf"),
               ("pin35 口径 window_glass_lit2", "window_glass_lit2.vtf")):
    p = GD + "\\" + f
    m = probe(p)
    rgb, _ = read(p)
    L = lum(rgb)
    pm, ps = P.proxy(L)
    print("%s  %d B  %dx%d  fmt=%d mips=%d" % (tag, m["chain"], m["w"], m["h"], m["fmt"], m["nm"]))
    print("    贴图级 mean %.1f std %.1f | 窗区(696面 UV 采样) mean %.2f std %.2f" % (L.mean(), L.std(), pm, ps))

