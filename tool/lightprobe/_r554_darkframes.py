# -*- coding: utf-8 -*-
"""R554 诊断：直接量 132 张实拍图的亮度，找出黑帧机位，再看那些机位附近的灯是否"埋在几何里"。

1) 读 pin8_216_b* 的 PNG，算平均亮度，列出 mean<40 / <60 的帧
2) 对黑帧机位，列出 2000u 内的灯：距离、是否落在某个 solid 的 bbox 内（= 灯埋进墙/地）
"""
import glob
import math
import os
import re
import sys

import numpy as np
from PIL import Image

sys.argv = ["x"]
import importlib.util
spec = importlib.util.spec_from_file_location("m9", r"D:\L4D2_Work\repo\tool\lightprobe\make_pin9_lightcoverage.py")
m9 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m9)

SHOT_DIRS = [r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\shots_v6\pin8_216_b1",
             r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\shots_v6\pin8_216_b2",
             r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\shots_v6\pin8_216_b3"]
NAME_RE = re.compile(r"_(-?\d+\.?\d*)_(-?\d+\.?\d*)_(-?\d+\.?\d*)_")

# 灯
buf = open(m9.SRC, "rb").read()
lights = m9.parse_lights(buf)
solids = m9.parse_solids(buf)
boxes = [s["bbox"] for s in solids]
print("灯 %d；solid bbox %d" % (len(lights), len(boxes)))


def inside_any(pt, pad=0.0):
    x, y, z = pt
    n = 0
    for (x0, y0, z0, x1, y1, z1) in boxes:
        if x0 - pad <= x <= x1 + pad and y0 - pad <= y <= y1 + pad and z0 - pad <= z <= z1 + pad:
            n += 1
    return n


rows = []
for d in SHOT_DIRS:
    for p in sorted(glob.glob(os.path.join(d, "*.png"))):
        im = Image.open(p).convert("RGB")
        a = np.asarray(im, dtype=np.float32)
        mean = float(a.mean())
        m = NAME_RE.search(os.path.basename(p))
        cam = tuple(float(m.group(i)) for i in (1, 2, 3)) if m else None
        rows.append((mean, os.path.basename(p), cam))

rows.sort()
print("\n最暗 20 张：")
for mean, name, cam in rows[:20]:
    print("  mean=%6.2f  %s" % (mean, name))

dark = [(mean, name, cam) for mean, name, cam in rows if mean < 40]
print("\nmean<40 的帧数: %d" % len(dark))

# 黑帧机位的相机坐标去重
cams = sorted({c for _m, _n, c in dark if c})
print("黑帧机位（去重）: %d 个" % len(cams))
for c in cams:
    print("\n机位 (%.1f, %.1f, %.1f):" % c)
    near = sorted(((math.dist(c, l), l) for l in lights), key=lambda x: x[0])[:6]
    for d, l in near:
        k = inside_any(l)
        print("    灯距 %7.1f u  灯位 (%7.1f,%7.1f,%7.1f)  被 %d 个 solid bbox 包住"
              % (d, l[0], l[1], l[2], k))