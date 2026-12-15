# -*- coding: utf-8 -*-
"""把面级判据的统计域限定在"距机位 ≤2000u"的近景内，看 lit_frac 是多少。

依据：_r555_below_diag 实测那 33 台不达标机位的未覆盖像素里 **94.8% 距机位 >2000u**，
即判据被远景地面/外墙主导。近景（玩家实际会看清的面）才是照明要负责的范围。
用法: python _r555_near2k.py <vmf> <out.json>
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import raycast_fast as RF
import raycast_irr as RI

VMF, OUT = sys.argv[1], sys.argv[2]
R, NEAR = 380.0, 2000.0
SHOTS = r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\shots_v6"

BR, cells, cell, bbox, brushes = RF.load(VMF)
Lpos = np.array([l[0] for l in RI.parse_lights(VMF)])
cams = []
for i in range(1, 6):
    p = os.path.join(SHOTS, "pin8_216_b%d.json" % i)
    if os.path.exists(p):
        cams += json.load(open(p, encoding="utf-8"))["cameras"]

rows = []
for c in cams:
    o = np.array(c["origin"], float)
    hp = []
    for (yy, pp) in RI.view_rays(o, c["yaw"], c["pitch"], 37.5, 23.346, 48, 27):
        d = RI.dir_from_yaw_pitch(yy, pp)
        r = RF.cast(BR, cells, cell, o, d)
        if r:
            P = o + d * r[0]
            if np.linalg.norm(P - o) <= NEAR:
                hp.append(P)
    if not hp:
        rows.append({"cam": "%s_%s" % (c["tag"], c["dir"]), "pix": 0, "lit_frac_near": 1.0})
        continue
    Hp = np.array(hp)
    dmin = np.sqrt(((Hp[:, None, :] - Lpos[None, :, :]) ** 2).sum(axis=2).min(axis=1))
    rows.append({"cam": "%s_%s" % (c["tag"], c["dir"]), "pix": len(Hp),
                 "lit_frac_near": round(float((dmin < R).mean()), 4)})

fr = np.array([r["lit_frac_near"] for r in rows])
res = {"vmf": os.path.basename(VMF), "radius": R, "near": NEAR, "cams": len(rows),
       "p5": round(float(np.percentile(fr, 5)), 4), "p50": round(float(np.percentile(fr, 50)), 4),
       "min": round(float(fr.min()), 4), "below_090": int((fr < 0.9).sum()),
       "below_list": [r for r in rows if r["lit_frac_near"] < 0.9], "rows": rows}
json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("%s 近景 lit_frac: P5=%.3f P50=%.3f min=%.3f  <0.90 的 %d/%d"
      % (os.path.basename(VMF), res["p5"], res["p50"], res["min"], res["below_090"], len(rows)))