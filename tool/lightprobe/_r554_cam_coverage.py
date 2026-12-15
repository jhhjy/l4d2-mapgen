# -*- coding: utf-8 -*-
"""R554 关键校验：把覆盖度量对到**实拍机位**上（文件名里带机位坐标）。

做三件事：
  1) 从 pin8_216_b* 的图片名解析机位坐标（去重）
  2) 用 pin8 的 200 盏灯算每个机位到最近灯的距离，排出最差的机位
  3) 与我方算的"地板 400u 网格覆盖"对照，看哪个度量真的抓得住那 15 张黑帧
"""
import glob
import math
import os
import re
import sys

sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
spec_path = r"D:\L4D2_Work\repo\tool\lightprobe\make_pin9_lightcoverage.py"
import importlib.util
spec = importlib.util.spec_from_file_location("m9", spec_path)
m9 = importlib.util.module_from_spec(spec)
sys.argv = ["x"]
spec.loader.exec_module(m9)

SHOT_DIRS = [r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\shots_v6\pin8_216_b1",
             r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\shots_v6\pin8_216_b2",
             r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\shots_v6\pin8_216_b3"]

NAME_RE = re.compile(r"_(-?\d+\.?\d*)_(-?\d+\.?\d*)_(-?\d+\.?\d*)_")

cams = {}
for d in SHOT_DIRS:
    for p in glob.glob(os.path.join(d, "*.png")):
        m = NAME_RE.search(os.path.basename(p))
        if not m:
            continue
        x, y, z = (float(m.group(i)) for i in (1, 2, 3))
        cams.setdefault((round(x, 1), round(y, 1), round(z, 1)), 0)
        cams[(round(x, 1), round(y, 1), round(z, 1))] += 1

print("实拍机位（去重）: %d 个（共 %d 张）" % (len(cams), sum(cams.values())))

buf = open(m9.SRC, "rb").read()
lights = m9.parse_lights(buf)
print("pin8 灯数: %d" % len(lights))

rows = []
for c in cams:
    dmin = min(math.dist(c, l) for l in lights)
    rows.append((dmin, c, cams[c]))
rows.sort(reverse=True)

print("\n机位 → 最近灯距离（最差 25 个）:")
for d, c, k in rows[:25]:
    print("  %7.1f u   (%7.1f, %7.1f, %6.1f)  %d 张" % (d, c[0], c[1], c[2], k))

buckets = [(0, 200), (200, 400), (400, 600), (600, 900), (900, 1500), (1500, 1e9)]
print("\n分布：")
for lo, hi in buckets:
    n = sum(1 for d, _c, _k in rows if lo <= d < hi)
    print("  %5.0f–%-5.0f u: %d 个机位" % (lo, hi, n))
print("\n最近灯 > 600u 的机位: %d 个；> 900u: %d 个"
      % (sum(1 for d, _c, _k in rows if d > 600), sum(1 for d, _c, _k in rows if d > 900)))