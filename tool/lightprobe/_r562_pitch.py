# -*- coding: utf-8 -*-
"""量旧窗玻璃贴图的窗格节奏（框线位置 + 格宽），新图必须沿用同一节奏"""
import sys
import numpy as np
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
from _vtf_io import read, lum
GD = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map"

rgb, _ = read(GD + r"\window_glass_lit.vtf")
l = lum(rgb)
top = l[:256]
cm = top.mean(axis=0)
rm = top.mean(axis=1)

def dips(prof, thr):
    out, i = [], 0
    while i < len(prof):
        if prof[i] < thr:
            j = i
            while j < len(prof) and prof[j] < thr:
                j += 1
            out.append((i, j - 1, round((i + j - 1) / 2.0, 1)))
            i = j
        else:
            i += 1
    return out

print("列均值 min=%.1f max=%.1f 中位 %.1f" % (cm.min(), cm.max(), np.median(cm)))
print("竖框暗段(<110)：", dips(cm, 110))
print("横框暗段(<110)：", dips(rm, 110))
print("列均值每 8px：", [int(cm[i]) for i in range(0, 512, 8)])
print("行均值每 8px：", [int(rm[i]) for i in range(0, 256, 8)])
