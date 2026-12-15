# -*- coding: utf-8 -*-
"""面级覆盖判据（R555 第三节）：216 机位 × 48×27 射线，统计每台"落点 380u 内有灯的像素比例"。

这是**几何量**，不经过渲染，不受曝光/tonemap 压缩影响 —— 因此可以当闸门。
验收线：216 台全部 lit_frac ≥ 0.90。

用法: python tool/lightprobe/face_coverage.py <vmf> <out.json> [--gw 48 --gh 27 --r 380]
"""
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import raycast_fast as RF
import raycast_irr as RI

VMF = sys.argv[1]
OUT = sys.argv[2]
GW = int(sys.argv[3]) if len(sys.argv) > 3 else 48
GH = int(sys.argv[4]) if len(sys.argv) > 4 else 27
R = float(sys.argv[5]) if len(sys.argv) > 5 else 380.0
SHOTS = r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\shots_v6"
BATCH = ["pin8_216_b%d" % i for i in range(1, 6)]

t0 = time.time()
BR, cells, cell, bbox, brushes = RF.load(VMF)
lights = RI.parse_lights(VMF)
Lpos = np.array([l[0] for l in lights])
print("%s: brush=%d 灯=%d 网格 %dx%d R=%.0f" % (os.path.basename(VMF), len(brushes), len(lights), GW, GH, R))

cams = []
for b in BATCH:
    p = os.path.join(SHOTS, b + ".json")
    if os.path.exists(p):
        cams += json.load(open(p, encoding="utf-8"))["cameras"]
print("机位 %d 台" % len(cams))

rows = []
for i, c in enumerate(cams):
    o = np.array(c["origin"], float)
    hits = []
    for (yy, pp) in RI.view_rays(o, c["yaw"], c["pitch"], 37.5, 23.346, GW, GH):
        d = RI.dir_from_yaw_pitch(yy, pp)
        r = RF.cast(BR, cells, cell, o, d)
        if r:
            hits.append(o + d * r[0])
    if not hits:
        rows.append({"cam": "%s_%s" % (c["tag"], c["dir"]), "hit_pixels": 0, "lit_frac": 0.0,
                     "unlit_examples": [], "origin": c["origin"]})
        continue
    H = np.array(hits)
    # 每个落点到全部灯的最近距离
    d2 = ((H[:, None, :] - Lpos[None, :, :]) ** 2).sum(axis=2)
    dmin = np.sqrt(d2.min(axis=1))
    lit = dmin < R
    unlit = H[~lit]
    ex = []
    if len(unlit):
        sel = np.linspace(0, len(unlit) - 1, min(5, len(unlit))).astype(int)
        ex = [[round(float(v), 1) for v in unlit[j]] for j in sel]
    rows.append({"cam": "%s_%s" % (c["tag"], c["dir"]), "hit_pixels": len(H),
                 "lit_frac": round(float(lit.mean()), 4), "unlit_examples": ex,
                 "origin": c["origin"]})
    if (i + 1) % 24 == 0:
        print("  %d/%d  %.1fs" % (i + 1, len(cams), time.time() - t0))

fr = np.array([r["lit_frac"] for r in rows])
bad = [r for r in rows if r["lit_frac"] < 0.90]
res = {"vmf": os.path.basename(VMF), "grid": [GW, GH], "radius": R, "cams": len(rows),
       "lit_frac_p5": round(float(np.percentile(fr, 5)), 4),
       "lit_frac_p50": round(float(np.percentile(fr, 50)), 4),
       "lit_frac_min": round(float(fr.min()), 4),
       "cams_below_090": len(bad),
       "below_list": [{"cam": r["cam"], "lit_frac": r["lit_frac"],
                       "hit_pixels": r["hit_pixels"], "origin": r["origin"]} for r in bad],
       "rows": rows}
json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("P5=%.3f P50=%.3f min=%.3f  <0.90 的机位 %d/%d  用时 %.1fs"
      % (res["lit_frac_p5"], res["lit_frac_p50"], res["lit_frac_min"], len(bad), len(rows), time.time() - t0))
print("已写", OUT)