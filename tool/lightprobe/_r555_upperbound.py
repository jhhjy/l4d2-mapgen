# -*- coding: utf-8 -*-
"""关键实验：**不设上限**、纯按 R555 面规则布灯（并在高墙上做垂直堆叠），lit_frac 的上界是多少。

目的：判断"0.90"是不是在任何灯数下都达不到。
如果"无上限面布灯"也只能到 0.6x，就证明判据在面布灯这一族里数学上不可达
（因为地面占 43.6% 的像素，而街道/广场中央离任何竖直面都 >380u）。
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import brush_faces as BF
import raycast_fast as RF
import raycast_irr as RI

BASE = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin8\golden_medium_wall_pin8.vmf"
SHOTS = r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\shots_v6"
R, STEP = 380.0, 600.0

brushes = BF.parse_faces(BASE)
BR, cells, cell, bbox, _ = RF.load(BASE)
L0 = [l[0] for l in RI.parse_lights(BASE)]
print("面=%d 既有灯=%d" % (sum(len(b["faces"]) for b in brushes), len(L0)))

new = []
for bi, b in enumerate(brushes):
    for f in b["faces"]:
        if abs(f["n"][2]) >= 0.3 or f["area"] < 20000 or f["area"] > 1e7:
            continue
        n = f["n"]
        hor = np.array([n[0], n[1], 0.0])
        hor /= np.linalg.norm(hor)
        u = np.array([-hor[1], hor[0], 0.0])
        cen = f["centroid"]
        proj = (f["pts"] - cen) @ u
        tmin, tmax = float(proj.min()), float(proj.max())
        length = tmax - tmin
        if length < 1.0:
            continue
        cols = [tmin + STEP * (i + 0.5) for i in range(max(1, int(math.floor(length / STEP))))]
        height = f["zmax"] - f["zmin"]
        rows = max(1, int(math.floor(height / STEP)) + (1 if height % STEP < 300 else 0))
        for t in cols:
            for r in range(rows):
                z = f["zmin"] + 180.0 + r * STEP
                if z > f["zmax"] + 200:
                    continue
                P = cen + u * t
                Q = np.array([P[0] + n[0] * 80.0, P[1] + n[1] * 80.0, z])
                if any(np.linalg.norm(Q - q) < 350.0 for q in new):
                    continue
                new.append(Q)
print("无上限面布灯：%d 盏（基座 %d）" % (len(new), len(L0)))

cams = []
for i in range(1, 6):
    p = os.path.join(SHOTS, "pin8_216_b%d.json" % i)
    if os.path.exists(p):
        cams += json.load(open(p, encoding="utf-8"))["cameras"]

LP = np.array(L0 + new)
fr = []
for c in cams:
    o = np.array(c["origin"], float)
    hp = []
    for (yy, pp) in RI.view_rays(o, c["yaw"], c["pitch"], 37.5, 23.346, 48, 27):
        d = RI.dir_from_yaw_pitch(yy, pp)
        r = RF.cast(BR, cells, cell, o, d)
        if r:
            hp.append(o + d * r[0])
    if not hp:
        fr.append(1.0)
        continue
    Hp = np.array(hp)
    dmin = np.sqrt(((Hp[:, None, :] - LP[None, :, :]) ** 2).sum(axis=2).min(axis=1))
    fr.append(float((dmin < R).mean()))
fr = np.array(fr)
print("\n无上限面布灯 lit_frac: P5=%.3f P50=%.3f min=%.3f  <0.90 的机位 %d/%d"
      % (np.percentile(fr, 5), np.percentile(fr, 50), fr.min(), int((fr < 0.9).sum()), len(fr)))
json.dump({"unlimited_face_lights": len(new), "base": len(L0),
           "p5": float(np.percentile(fr, 5)), "p50": float(np.percentile(fr, 50)),
           "min": float(fr.min()), "below": int((fr < 0.9).sum())},
          open(r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin10\face_cap_upperbound.json", "w",
               encoding="utf-8"), ensure_ascii=False, indent=1)
print("已写 face_cap_upperbound.json")