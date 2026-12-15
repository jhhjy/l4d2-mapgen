# -*- coding: utf-8 -*-
"""诊断那 33 台卡在 0.90 以下的机位：未覆盖落点离机位多远、是什么面。

目的：判断"lit_frac 0.90"这条判据是不是被远景地面主导（若是，则判据本身需要限定视野范围）。
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import raycast_fast as RF
import raycast_irr as RI

VMF = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin10b\golden_medium_wall_pin10b.vmf"
COV = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin10b\face_coverage.json"
SHOTS = r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\shots_v6"
R = 380.0

BR, cells, cell, bbox, brushes = RF.load(VMF)
Lpos = np.array([l[0] for l in RI.parse_lights(VMF)])
cov = json.load(open(COV, encoding="utf-8"))
bad = {b["cam"] for b in cov["below_list"]}
print("不达标机位 %d 台" % len(bad))

cams = []
for i in range(1, 6):
    p = os.path.join(SHOTS, "pin8_216_b%d.json" % i)
    if os.path.exists(p):
        cams += json.load(open(p, encoding="utf-8"))["cameras"]

rows = []
for c in cams:
    name = "%s_%s" % (c["tag"], c["dir"])
    if name not in bad:
        continue
    o = np.array(c["origin"], float)
    hp, nz = [], []
    for (yy, pp) in RI.view_rays(o, c["yaw"], c["pitch"], 37.5, 23.346, 48, 27):
        d = RI.dir_from_yaw_pitch(yy, pp)
        r = RF.cast(BR, cells, cell, o, d)
        if r:
            hp.append(o + d * r[0])
            nz.append(abs(BR[r[1]][r[2], 2]))
    hp = np.array(hp); nz = np.array(nz)
    dmin = np.sqrt(((hp[:, None, :] - Lpos[None, :, :]) ** 2).sum(axis=2).min(axis=1))
    dist = np.linalg.norm(hp - o, axis=1)
    un = dmin >= R
    rows.append({"cam": name, "lit": float((~un).mean()), "n": len(hp),
                 "unlit_frac": float(un.mean()),
                 "unlit_far2000": float((un & (dist > 2000)).mean()),
                 "unlit_ground": float((un & (nz > 0.7)).mean()),
                 "unlit_dist_p50": float(np.median(dist[un])) if un.any() else 0.0})

rows.sort(key=lambda r: r["lit"])
print("%-14s %6s %6s %8s %8s %8s" % ("cam", "lit", "像素", "未覆盖", "其中>2000u", "其中地面"))
for r in rows:
    print("%-14s %.3f %6d %8.3f %8.3f %8.3f"
          % (r["cam"], r["lit"], r["n"], r["unlit_frac"], r["unlit_far2000"], r["unlit_ground"]))
U = np.array([r["unlit_frac"] for r in rows])
F = np.array([r["unlit_far2000"] for r in rows])
G = np.array([r["unlit_ground"] for r in rows])
print("\n汇总: 未覆盖像素里 距机位>2000u 占 %.1f%%、地面占 %.1f%%"
      % (100 * F.sum() / U.sum(), 100 * G.sum() / U.sum()))
json.dump(rows, open(os.path.join(os.path.dirname(COV), "below090_diag.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("已写 below090_diag.json")