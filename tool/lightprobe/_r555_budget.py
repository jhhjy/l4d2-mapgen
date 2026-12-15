# -*- coding: utf-8 -*-
"""R555 量化实验：面级判据 lit_frac ≥0.90 到底需要多少盏灯。

不产出交付用的 VMF（先用它算出需要的灯数，供主代理裁定 cap/判据），
但它会把算出来的方案写成 pin10c 的 VMF 供对照。

做法（贪心热点覆盖）：
  1. 216 机位 × 48×27 的全部落点（279,936 个）当"要覆盖的像素"
  2. 落点按 400u 体素分箱；每轮取"未覆盖落点最多"的体素，在体素内未覆盖落点的质心处放一盏灯
  3. 灯用与 pin10 同规格（255 245 225 70 / _distance 350），但**判据半径按 380** 算
  4. 直到 lit_frac ≥ 0.90 或灯数到 2000
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import raycast_fast as RF
import raycast_irr as RI

BASE = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin10\golden_medium_wall_pin10.vmf"
OUT_DIR = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin10c"
SHOTS = r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\shots_v6"
R = 380.0
VOX = 400.0
TARGET = 0.90
MAX_L = 2000

BR, cells, cell, bbox, brushes = RF.load(BASE)
lights = RI.parse_lights(BASE)
Lpos = np.array([l[0] for l in lights])
print("基座灯 %d" % len(Lpos))

cams = []
for i in range(1, 6):
    p = os.path.join(SHOTS, "pin8_216_b%d.json" % i)
    if os.path.exists(p):
        cams += json.load(open(p, encoding="utf-8"))["cameras"]
print("机位 %d" % len(cams))

# ---- 全部落点（分机位存，便于按机位算 lit_frac）----
per_cam = []
allpts = []
for ci, c in enumerate(cams):
    o = np.array(c["origin"], float)
    hp = []
    for (yy, pp) in RI.view_rays(o, c["yaw"], c["pitch"], 37.5, 23.346, 48, 27):
        d = RI.dir_from_yaw_pitch(yy, pp)
        r = RF.cast(BR, cells, cell, o, d)
        if r:
            hp.append(o + d * r[0])
    hp = np.array(hp) if hp else np.zeros((0, 3))
    per_cam.append(hp)
    allpts.append(hp)
    if (ci + 1) % 48 == 0:
        print("  打点 %d/%d" % (ci + 1, len(cams)))
H = np.vstack(allpts)
print("落点总数 %d" % len(H))

# ---- 覆盖状态 ----
def lit_mask(points, lpos):
    if len(lpos) == 0:
        return np.zeros(len(points), bool)
    # 分块算，避免 279936×N 的内存炸
    out = np.zeros(len(points), bool)
    for s in range(0, len(points), 20000):
        seg = points[s:s + 20000]
        d2 = ((seg[:, None, :] - lpos[None, :, :]) ** 2).sum(axis=2)
        out[s:s + 20000] = d2.min(axis=1) < R * R
    return out


lit = lit_mask(H, Lpos)
print("基座 lit_frac=%.3f" % lit.mean())

# ---- 体素分箱（只用未覆盖点）----
key = np.floor(H / VOX).astype(np.int64)
mask_un = ~lit
codes = key[:, 0] * 1000000 + key[:, 1] * 1000 + key[:, 2]
uniq, inv = np.unique(codes[mask_un], return_inverse=True)
cnt = np.bincount(inv)
order = np.argsort(-cnt)
print("未覆盖落点 %d，涉及体素 %d" % (mask_un.sum(), len(uniq)))

added = []
lit2 = lit.copy()
for step, u in enumerate(order):
    if lit2.mean() >= TARGET or len(added) >= MAX_L:
        break
    sel = np.where(mask_un & (codes == uniq[u]))[0]
    sel = sel[~lit2[sel]]
    if len(sel) < 5:
        continue
    P = H[sel].mean(axis=0)
    # 灯放在该点上方 150u（这里不限于竖直面：实验目的是量"达标需要多少灯"）
    Q = np.array([P[0], P[1], P[2] + 150.0])
    if any(np.linalg.norm(m_k - Q) < 200.0 for m_k in added):
        continue
    added.append(Q)
    # 更新覆盖：只看该灯附近
    near = np.linalg.norm(H - Q, axis=1) < R
    lit2 |= near
    if len(added) % 100 == 0:
        print("  灯 %d  lit_frac=%.3f" % (len(added), lit2.mean()))

fr = []
for hp in per_cam:
    if len(hp) == 0:
        fr.append(0.0)
        continue
    d2 = ((hp[:, None, :] - np.array(added)[None, :, :]) ** 2).sum(axis=2) if added else None
    dmin = np.sqrt(d2.min(axis=1)) if added else np.full(len(hp), 1e9)
    dmin0 = np.sqrt(((hp[:, None, :] - Lpos[None, :, :]) ** 2).sum(axis=2).min(axis=1))
    fr.append(float(np.minimum(dmin, dmin0).__lt__(R).mean()))
fr = np.array(fr)
print("\n=== 贪心补灯结果 ===")
print("新增灯 %d 盏（基座 %d）  总体 lit_frac=%.3f" % (len(added), len(Lpos), lit2.mean()))
print("按机位: P5=%.3f P50=%.3f min=%.3f  <0.90 的机位 %d/%d"
      % (np.percentile(fr, 5), np.percentile(fr, 50), fr.min(), int((fr < 0.9).sum()), len(fr)))

json.dump({"target": TARGET, "radius": R, "vox": VOX, "base_lights": len(Lpos),
           "added": len(added), "overall_lit_frac": float(lit2.mean()),
           "per_cam_p5": float(np.percentile(fr, 5)), "per_cam_p50": float(np.percentile(fr, 50)),
           "per_cam_min": float(fr.min()), "cams_below_090": int((fr < 0.9).sum()),
           "lights": [list(map(lambda v: round(float(v), 1), q)) for q in added]},
          open(os.path.join(r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin10", "coverage_budget.json"), "w",
               encoding="utf-8"), ensure_ascii=False, indent=1)
print("已写 coverage_budget.json")