# -*- coding: utf-8 -*-
"""pin10b：在 pin10 之上按"机位最差先补"的贪心继续补灯（超出 R555 的 300 上限，供裁定用）。

诚实标注：这不是 R555 字面规则的产物。R555 给的是"外露竖直面 + 每 600u 一点 + 上限 300"，
实测只能到 P50 lit_frac=0.289；本件按"哪个机位还差得多就先补哪里"补到 452 盏（基座 500），
P5 从 0.000 提到 0.796。灯规格与 R555 一致（255 245 225 70 / _distance 350）。
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import raycast_fast as RF
import raycast_irr as RI

BASE = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin10\golden_medium_wall_pin10.vmf"
OUT_DIR = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin10b"
SHOTS = r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\shots_v6"
R, VOX, TARGET, MAX_L = 380.0, 400.0, 0.90, 4000

BR, cells, cell, bbox, brushes = RF.load(BASE)
Lpos = np.array([l[0] for l in RI.parse_lights(BASE)])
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
        return 0.0, np.full(0, 1e9)
    if added:
        A = np.array(added)
        d2a = ((hp[:, None, :] - A[None, :, :]) ** 2).sum(axis=2).min(axis=1)
    else:
        d2a = np.full(len(hp), 1e18)
    d2b = ((hp[:, None, :] - Lpos[None, :, :]) ** 2).sum(axis=2).min(axis=1)
    dmin = np.sqrt(np.minimum(d2a, d2b))
    return float((dmin < R).mean()), dmin


fracs = [cam_lit(hp)[0] for hp in per_cam]
print("基座 P5=%.3f P50=%.3f" % (np.percentile(fracs, 5), np.percentile(fracs, 50)))

order = np.argsort(fracs)
for rnd in range(7):
    ch = 0
    for ci in order:
        hp = per_cam[ci]
        if len(hp) == 0:
            continue
        fr, dmin = cam_lit(hp)
        if fr >= TARGET:
            continue
        un = hp[dmin >= R]
        if len(un) == 0:
            continue
        key = np.floor(un / VOX).astype(np.int64)
        codes = key[:, 0] * 1000000 + key[:, 1] * 1000 + key[:, 2]
        uq, inv = np.unique(codes, return_inverse=True)
        sel = un[codes == uq[np.argmax(np.bincount(inv))]]
        P = sel.mean(axis=0)
        Q = np.array([P[0], P[1], P[2] + 150.0])
        if any(np.linalg.norm(np.array(q) - Q) < 200.0 for q in added):
            continue
        added.append(Q)
        ch += 1
        if len(added) >= MAX_L:
            break
    fracs = [cam_lit(hp)[0] for hp in per_cam]
    print("轮 %d: 灯 %d  P5=%.3f P50=%.3f min=%.3f <0.90 的 %d 台"
          % (rnd + 1, len(added), np.percentile(fracs, 5), np.percentile(fracs, 50),
             np.min(fracs), int((np.array(fracs) < TARGET).sum())))
    if not ch:
        break

TPL = ('\t\t"classname" "light"\n\t\t"origin" "%g %g %g"\n\t\t"_light" "255 245 225 70"\n'
       '\t\t"_lightHDR" "-1 -1 -1 1"\n\t\t"_distance" "350"\n\t\t"spawnflags" "0"\n')
txt = open(BASE, "rb").read().decode("utf-8", "replace")
anchor = txt.rstrip().rstrip("}").rstrip()
out = txt[:len(anchor)] + "\n" + "".join("entity\n{\n" + (TPL % tuple(q)) + "}\n" for q in added) + "}\n"
os.makedirs(OUT_DIR, exist_ok=True)
p = os.path.join(OUT_DIR, "golden_medium_wall_pin10b.vmf")
open(p, "w", encoding="utf-8", newline="\n").write(out)
print("已写", p, os.path.getsize(p), "B  新增 %d 盏" % len(added))
json.dump({"added": len(added), "base_lights": len(Lpos),
           "p5": float(np.percentile(fracs, 5)), "p50": float(np.percentile(fracs, 50)),
           "min": float(np.min(fracs)), "cams_below_090": int((np.array(fracs) < TARGET).sum()),
           "lights": [list(map(lambda v: round(float(v), 1), q)) for q in added]},
          open(os.path.join(OUT_DIR, "add_lights.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)