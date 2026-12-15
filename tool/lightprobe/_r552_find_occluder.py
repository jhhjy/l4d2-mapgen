# -*- coding: utf-8 -*-
"""找出 D3_05 北面那两扇窗前的遮挡片（urban_glass_03）到底是哪几个 brush"""
import sys, json, numpy as np
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import raycast_fast as RF
import raycast_irr as RI
VMF = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_r552_d2d3\r552_d2d3.vmf"
BR, cells, cell, bbox, brushes = RF.load(VMF)
# 北内侧 (+) 法线 +y，外皮 y=2005
for name, cx in (("D3_05北内", (2832.50+3311.59)/2), ("D3_05北内东", (3439.59+3918.68)/2)):
    for dz in (-40, 0, 40):
        o = np.array([cx, 2005.0 + 30.0, 420.0 + 126.0 + dz])
        d = np.array([0.0, -1.0, 0.0])
        t = 0.0
        hits = []
        for k in range(6):
            r = RF.cast_ex(brushes, BR, cells, cell, o + d * t, d, 200.0)
            if r is None:
                break
            tt, bid, fidx, mat = r
            hits.append((round(tt, 1), mat, bid))
            t += tt + 0.4
        print("%-10s dz%+d  hits:" % (name, dz), hits)
        break
# 列出全部 urban_glass / metalwall003a 邻近 y=2005 的 brush
print("\n=== y 在 1995..2030 的玻璃/金属框 brush ===")
import re
txt = open(VMF, "rb").read().decode("utf-8", "replace")
spans = re.findall(r'(?m)^[ \t]*\{[ \t]*\r?\n', txt)
for i, b in enumerate(brushes):
    ys = []
    mats = set()
    for f in b["faces"]:
        ys += [f["pts"][k][1] for k in range(len(f["pts"]))]
        mats.add(f.get("mat", "?"))
    if not ys:
        continue
    lo, hi = min(ys), max(ys)
    if 1995 < hi < 2035 and "glass/urban_glass_03" in mats:
        print("  #%d y[%.2f,%.2f] mat=%s n_faces=%d" % (i, lo, hi, sorted(mats), len(b["faces"])))
