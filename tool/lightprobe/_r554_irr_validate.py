# -*- coding: utf-8 -*-
"""用 pin8 的 132 张实拍验证"视线落点辐照度"能不能预测黑帧。

判据好不好只看一件事：能不能把 15 张 mean<40 的帧挑出来。
输出：
  1. 每帧 predicted / observed，Pearson r
  2. 实测黑帧在预测升序里的平均分位（0.5=随机，越小越好）
"""
import glob
import json
import os
import re
import sys
import time

import numpy as np
from PIL import Image

sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import raycast_irr as R

VMF = sys.argv[1] if len(sys.argv) > 1 else \
    r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin8\golden_medium_wall_pin8.vmf"
SHOTS = r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\shots_v6"
BATCH = ["pin8_216_b1", "pin8_216_b2", "pin8_216_b3"]
NAME_RE = re.compile(r"_(-?\d+\.\d+)_(-?\d+\.\d+)_(-?\d+\.\d+)_(.)\.png$")

t0 = time.time()
brushes = R.parse_brushes(VMF)
grid = R.Grid(brushes)
lights = R.parse_lights(VMF)
sun = R.parse_sun(VMF)
print("brush=%d  grid cells=%d  lights=%d" % (len(brushes), len(grid.cells), len(lights)))
sun_col, sun_b, sun_pitch, sun_yaw = sun
print("sun: col=%s b=%.3f pitch=%.1f yaw=%.1f" % (np.round(sun_col, 3), sun_b, sun_pitch, sun_yaw))
sun_dir = R.dir_from_yaw_pitch(sun_yaw, sun_pitch)

Lpos = np.array([l[0] for l in lights])
Lcol = np.array([l[1] for l in lights])
Lbri = np.array([l[2] for l in lights]) * 255.0        # 回到 0-255 量纲
Ldist = np.array([l[3] if l[3] else 0.0 for l in lights])
Lreach = np.where(Ldist > 0, Ldist, 20000.0)
AMB = float(np.mean(np.array([130, 140, 155]) / 255.0)) * 92.0 / 255.0 * 0.55

GW, GH = 12, 7

# 图名索引：(x,y,z,方向字) -> png
idx = {}
for b in BATCH:
    for p in glob.glob(os.path.join(SHOTS, b, "*.png")):
        m = NAME_RE.search(os.path.basename(p))
        if m:
            idx[(round(float(m.group(1)), 1), round(float(m.group(2)), 1),
                 round(float(m.group(3)), 1), m.group(4))] = p
print("图名索引 %d 张" % len(idx))


def predict(cam):
    o = np.array(cam["origin"], float)
    Es = []
    for (yy, pp) in R.view_rays(o, cam["yaw"], cam["pitch"], 37.5, 23.346, GW, GH):
        d = R.dir_from_yaw_pitch(yy, pp)
        hit = R.ray_hit(grid, o, d, 20000.0)
        if hit is None:
            continue
        t, face, bi = hit
        P = o + d * t
        n = grid.brushes[bi]["planes"][face, :3].copy()
        if np.dot(n, d) > 0:
            n = -n
        ndl = max(0.0, float(np.dot(n, -sun_dir)))
        sun_term = 0.0
        if ndl > 0:
            if R.ray_hit(grid, P + n * 2.0 - sun_dir * 2.0, -sun_dir, 20000.0) is None:
                sun_term = sun_b * 255.0 * ndl
        v = Lpos - P
        dist = np.linalg.norm(v, axis=1)
        fall = np.clip(1.0 - dist / Lreach, 0.0, None)
        cost = np.divide(v, dist[:, None], out=np.zeros_like(v), where=dist[:, None] > 1e-6)
        ndlp = np.clip(cost @ n, 0.0, None)
        pt = float(np.mean(Lcol, axis=1) @ (Lbri * fall * ndlp))
        Es.append(sun_term + pt + AMB * 255.0)
    return float(np.mean(Es)) if Es else 0.0


rows, pred = [], []
for b in BATCH:
    jp = os.path.join(SHOTS, b + ".json")
    if not os.path.exists(jp):
        print("缺", jp)
        continue
    for c in json.load(open(jp, encoding="utf-8"))["cameras"]:
        ox, oy, oz = [round(float(x), 1) for x in c["origin"]]
        key = (ox, oy, oz, c["dir"][0])
        png = idx.get(key)
        if png is None:
            continue
        pred.append(predict(c))
        rows.append((c, png))
        if len(rows) % 20 == 0:
            print("  %d 帧  %.1fs" % (len(rows), time.time() - t0))

O = np.array([np.asarray(Image.open(p).convert("RGB"), dtype=np.float32).mean() for _, p in rows])
Pp = np.array(pred)
r = float(np.corrcoef(Pp, O)[0, 1]) if len(Pp) > 2 else float("nan")
print("\n配对 %d 帧  Pearson r = %.3f" % (len(Pp), r))
dark = O < 40
res = {"n": len(Pp), "pearson_r": r, "amb": AMB}
if dark.sum() > 0:
    rank = np.argsort(np.argsort(Pp)) / max(len(Pp) - 1, 1)
    print("实测 mean<40: %d 帧；这些帧在预测升序里的平均分位 = %.3f （0.5=随机，越小越好）"
          % (dark.sum(), float(rank[dark].mean())))
    res["dark_n"] = int(dark.sum())
    res["dark_rank_mean"] = float(rank[dark].mean())
    # 明细：最暗 15 帧
    order = np.argsort(O)[:15]
    print("\n最暗 15 帧（observed / predicted / 文件）:")
    det = []
    for i in order:
        print("   %6.2f / %7.1f  %s" % (O[i], Pp[i], os.path.basename(rows[i][1])))
        det.append({"obs": round(float(O[i]), 2), "pred": round(float(Pp[i]), 1),
                    "file": os.path.basename(rows[i][1])})
    res["darkest15"] = det
# 另存全量配对，便于事后换阈值复核（上一版只存了摘要，导致无法回算判别力）
res["pairs"] = [[round(float(a), 3), round(float(b), 2), os.path.basename(rows[i][1])]
                for i, (a, b) in enumerate(zip(Pp, O))]
json.dump(res, open(os.path.join(os.path.dirname(VMF), "irr_validate.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("\n已写 irr_validate.json  用时 %.1fs" % (time.time() - t0))