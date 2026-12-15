# -*- coding: utf-8 -*-
"""R554 收尾：给 light_coverage.json 补两段实测对照，并如实记录该判据的局限。

补的内容：
  cam_coverage：22 个实拍机位（去重）到最近灯的距离（pin8 现状 / pin9 新灯后）
  observed_dark：直接从 132 张 pin8 实拍图量出来的暗帧（mean<40）——作为判据的 ground truth
  limitation：把"地板网格判据在 pin8 上就返回 uncovered=0"这件事写进 JSON，防止它被当合格证用

用法: python tool/lightprobe/_r554_augment_coverage.py
"""
import glob
import importlib.util
import json
import math
import os
import re
import sys

import numpy as np
from PIL import Image

spec = importlib.util.spec_from_file_location("m9", r"D:\L4D2_Work\repo\tool\lightprobe\make_pin9_lightcoverage.py")
m9 = importlib.util.module_from_spec(spec)
sys.argv = ["x"]
spec.loader.exec_module(m9)

COV = os.path.join(m9.DST_DIR, "light_coverage.json")
SHOT_DIRS = [r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\shots_v6\pin8_216_b1",
             r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\shots_v6\pin8_216_b2",
             r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\shots_v6\pin8_216_b3"]
NAME_RE = re.compile(r"_(-?\d+\.?\d*)_(-?\d+\.?\d*)_(-?\d+\.?\d*)_")

cov = json.load(open(COV, encoding="utf-8"))

# pin9 的灯（含新增）
pin9 = open(m9.DST, "rb").read()
lights9 = m9.parse_lights(pin9)
pin8 = open(m9.SRC, "rb").read()
lights8 = m9.parse_lights(pin8)

cams = {}
for d in SHOT_DIRS:
    for p in glob.glob(os.path.join(d, "*.png")):
        m = NAME_RE.search(os.path.basename(p))
        if m:
            cams[(round(float(m.group(1)), 1), round(float(m.group(2)), 1), round(float(m.group(3)), 1))] = 1

cam_rows = []
for c in sorted(cams):
    d8 = min(math.dist(c, l) for l in lights8)
    d9 = min(math.dist(c, l) for l in lights9)
    cam_rows.append({"cam": list(c), "nearest_light_pin8": round(d8, 1), "nearest_light_pin9": round(d9, 1)})
cov["cam_coverage"] = {"cams": len(cam_rows), "rows": cam_rows,
                       "dist_max_pin8": round(max(r["nearest_light_pin8"] for r in cam_rows), 1),
                       "dist_max_pin9": round(max(r["nearest_light_pin9"] for r in cam_rows), 1)}

# 实测暗帧（ground truth）
means = []
for d in SHOT_DIRS:
    for p in sorted(glob.glob(os.path.join(d, "*.png"))):
        a = np.asarray(Image.open(p).convert("RGB"), dtype=np.float32)
        means.append((float(a.mean()), os.path.basename(p)))
dark = [(m, n) for m, n in means if m < 40]
cov["observed_dark"] = {
    "frames_total": len(means),
    "frames_mean_lt_40": len(dark),
    "worst": [{"mean": round(m, 2), "file": n} for m, n in sorted(means)[:15]],
}

cov["limitation"] = (
    "该判据（可走面 400u 网格 → 最近灯距离 < 600u）在 pin8 上就已经返回 uncovered_600u=0、dist_max=548.7，"
    "而 pin8 实拍里有 15/132 帧 mean<40（最暗 6.84）。说明'离灯近'不等于'看得见的表面被打到光'："
    "灯在机位 300–575u 内，但视线落点（墙、地）常在 _distance=380 的 reach 之外。"
    "因此 uncovered_600u==0 不能当唯一合格证，需配合视线落点判据（见 reports/r554_light_coverage.md 第 4 节）。"
)

json.dump(cov, open(COV, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("已更新", COV)
print("cam_coverage: %d 个机位，pin8 最差 %.1f u，pin9 最差 %.1f u"
      % (cov["cam_coverage"]["cams"], cov["cam_coverage"]["dist_max_pin8"], cov["cam_coverage"]["dist_max_pin9"]))
print("observed_dark: %d/%d 帧 mean<40" % (cov["observed_dark"]["frames_mean_lt_40"], cov["observed_dark"]["frames_total"]))