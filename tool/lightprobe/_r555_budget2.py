# -*- coding: utf-8 -*-
"""R555 量化实验 2：要做到"**216 台全部** lit_frac ≥0.90"，到底需要多少盏灯。

上一版按全局均值贪心，781 盏只把总体做到 0.900，但按机位 P5 只有 0.590、67 台不达标。
本版按**机位最差的先补**：每轮机位排序，补到该机位 0.90 为止。
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import raycast_fast as RF
import raycast_irr as RI

BASE = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin10\golden_medium_wall_pin10.vmf"
OUTJ = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin10\coverage_budget_percam.json"
SHOTS = r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\shots_v6"
R, VOX, TARGET, MAX_L = 380.0, 400.0, 0.90, 4000

BR, cells, cell, bbox, brushes = RF.load(BASE)
lights = RI.parse_lights(BASE)
Lpos = np.array([l[0] for l in lights])
cams = []
for i in range(1, 6):
    p = os.path.join(SHOTS, "pin8_216_b%d.json" % i)
    if os.path.exists(p):
        cams += json.load(open(p, encoding="utf-8"))["cameras"]

per_cam = []
for c in cams:
    o = np.array(c["origin"], float)
    hp = []
    for (yy, pp) in RI.view_rays(o, c["yaw"], c["pitch"], 37.5, 23.346, 48, 27):
        d = RI.dir_from_yaw_pitch(yy, pp)
        r = RF.cast(BR, cells, cell, o, d)
        if r:
            hp.append(o + d * r[0])
    per_cam.append(np.array(hp) if hp else np.zeros((0, 3)))
print("机位 %d" % len(per_cam))

added = []


def cam_lit(hp):
    if len(hp) == 0:
        return 0.0, None
    if added:
        A = np.array(added)
        d2a = ((hp[:, None, :] - A[None, :, :]) ** 2).sum(axis=2).min(axis=1)
    else:
        d2a = np.full(len(hp), 1e18)
    d2b = ((hp[:, None, :] - Lpos[None, :, :]) ** 2).sum(axis=2).min(axis=1)
    dmin = np.sqrt(np.minimum(d2a, d2b))
    return float((dmin < R).mean()), dmin


fracs = [cam_lit(hp)[0] for hp in per_cam]
print("基座: P5=%.3f P50=%.3f min=%.3f <0.90 的 %d 台"
      % (np.percentile(fracs, 5), np.percentile(fracs, 50), np.min(fracs),
         int((np.array(fracs) < TARGET).sum())))

order = np.argsort(fracs)
for round_i in range(6):
    changed = 0
    for ci in order:
        hp = per_cam[ci]
        if len(hp) == 0:
            continue
        fr, dmin = cam_lit(hp)
        if fr >= TARGET:
            continue
        # 本机位未覆盖点 → 按 400u 体素取热点
        un = hp[dmin >= R]
        if len(un) == 0:
            continue
        key = np.floor(un / VOX).astype(np.int64)
        codes = key[:, 0] * 1000000 + key[:, 1] * 1000 + key[:, 2]
        uq, inv = np.unique(codes, return_inverse=True)
        cnt = np.bincount(inv)
        best = uq[np.argmax(cnt)]
        sel = un[codes == best]
        P = sel.mean(axis=0)
        Q = np.array([P[0], P[1], P[2] + 150.0])
        if any(np.linalg.norm(np.array(q) - Q) < 200.0 for q in added):
            continue
        added.append(Q)
        changed += 1
        if len(added) >= MAX_L:
            break
    fracs = [cam_lit(hp)[0] for hp in per_cam]
    print("第 %d 轮后: 灯 %d  总体 P5=%.3f P50=%.3f min=%.3f <0.90 的 %d 台"
          % (round_i + 1, len(added), np.percentile(fracs, 5), np.percentile(fracs, 50),
             np.min(fracs), int((np.array(fracs) < TARGET).sum())))
    if not changed or len(added) >= MAX_L:
        break

json.dump({"target": TARGET, "radius": R, "vox": VOX, "base_lights": len(Lpos),
           "added": len(added), "per_cam_p5": float(np.percentile(fracs, 5)),
           "per_cam_p50": float(np.percentile(fracs, 50)), "per_cam_min": float(np.min(fracs)),
           "cams_below_090": int((np.array(fracs) < TARGET).sum()),
           "fracs": [round(float(x), 3) for x in fracs]},
          open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("已写", OUTJ)