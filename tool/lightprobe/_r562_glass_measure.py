# -*- coding: utf-8 -*-
"""R562：量现有 window_glass_lit 的窗格布局（框线位置/框宽/玻璃底色），同时量容器头
——新贴图必须沿用同一套格子节奏，否则窗格会从 1.5m 变成别的尺寸。
"""
import sys
import numpy as np
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
from _vtf import vtf_load
import struct

P = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map\window_glass_lit.vtf"
R = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map\roof.vtf"

rgb, w, h, mips, fmt = vtf_load(P)
lum = 0.2126*rgb[:,:,0] + 0.7152*rgb[:,:,1] + 0.0722*rgb[:,:,2]

print("== 现有 window_glass_lit ==")
print("  size=%dx%d  file=%d" % (w, h, len(open(P,"rb").read())))
# 只看上半张（下半张是已知的乱格）
top = lum[:256]
colmin = top.min(axis=0)      # 每列最暗值：框线所在列会很暗
rowmin = top.min(axis=1)
def runs(mask):
    out, i = [], 0
    while i < len(mask):
        if mask[i]:
            j = i
            while j < len(mask) and mask[j]:
                j += 1
            out.append((i, j-1, j-i)); i = j
        else:
            i += 1
    return out
print("  竖框（列最暗 <90 的连续段）：", runs(colmin < 90))
print("  横框（行最暗 <90 的连续段）：", runs(rowmin < 90))
# 玻璃底色：取 0..100 x 0..100 区域的中位色
patch = rgb[20:120, 20:120]
print("  玻璃底色中位 RGB = %s" % np.median(patch.reshape(-1,3), axis=0))
print("  玻璃区 luma 中位 %.0f  p10=%.0f p90=%.0f" % (np.median(lum[20:120,20:120]),
      np.percentile(lum[20:120,20:120],10), np.percentile(lum[20:120,20:120],90)))

print("\n== 容器头 ==")
for name, path in (("glass", P), ("roof", R)):
    d = open(path,"rb").read()
    hsize, ww, hh = struct.unpack_from("<IHH", d, 12)
    fm = struct.unpack_from("<I", d, 52)[0]
    nm = d[64]
    bpp = {3:3, 12:4, 13:0}.get(fm, 0)
    chain = sum(max(1,(ww>>i)) * max(1,(hh>>i)) * bpp for i in range(nm)) if bpp else 0
    print("  %-5s hsize=%d  %dx%d fmt=%d numMips=%d  file=%d  chain=%d  tail=%d"
          % (name, hsize, ww, hh, fm, nm, len(d), chain, len(d)-hsize-chain))
    print("        version=%s flags=%s" % (struct.unpack_from("<II", d, 4), struct.unpack_from("<I", d, 20)))
    print("        header bytes: %s" % d[:hsize].hex()[:200])
