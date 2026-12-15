# -*- coding: utf-8 -*-
"""R555 pin10：面布灯，只补空洞。

严格按 R555 六条执行（顺序即实现顺序）：
  1. 外露竖直面：|nz|<0.3、面积 ≥20000、沿法线外侧 16u 处打 32u 短射线打不到东西
  2. 沿面长每 600u 取一点（面短于 600u 取中点）
  3. 该点 380u 内已有灯 → 跳过（基座 pin8 的 200 盏全部计入；pin9 那 21 盏已随 pin9 否决）
  4. 灯位 = 面上该点沿法线外移 80u；z = 该面底边 + 180；_light "255 245 225 70"、_distance "350"
  5. 新灯之间去重 350u
  6. 上限 300 盏

另：兜底 6 灯（255 240 210）在 pin8 里本来就是 30，本件不动 → 满足 R555 第 7 条"恢复 30"。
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
OUT_DIR = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin10"
OUT = os.path.join(OUT_DIR, "golden_medium_wall_pin10.vmf")

AREA_MIN = 20000.0
NZ_MAX = 0.3
PROBE_OFF = 16.0
PROBE_LEN = 32.0
STEP = 600.0
SKIP_R = 380.0
OUT_OFF = 80.0
Z_OFF = 180.0
DEDUP = 350.0
CAP = 300

print("载入几何…")
brushes = BF.parse_faces(BASE)
BR, cells, cell, bbox, _ = RF.load(BASE)
lights = RI.parse_lights(BASE)
print("brush=%d  面=%d  既有灯=%d" % (len(brushes), sum(len(b["faces"]) for b in brushes), len(lights)))

Lpos = np.array([l[0] for l in lights]) if lights else np.zeros((0, 3))

# ---- 1. 外露竖直面 ----
cand_faces = []
probe_hit = 0
for bi, b in enumerate(brushes):
    for f in b["faces"]:
        if abs(f["n"][2]) >= NZ_MAX:
            continue
        if f["area"] < AREA_MIN or f["area"] > 1e7:      # 1e7 以上是病态面，排除
            continue
        c = f["centroid"]
        n = f["n"]
        o = c + n * PROBE_OFF
        if RF.cast(BR, cells, cell, o, n, PROBE_LEN) is not None:
            probe_hit += 1
            continue
        cand_faces.append((bi, f))
print("竖直面候选（面积≥2e4）= %d，其中被 16u 外短射线挡住 %d，外露 %d"
      % (len(cand_faces) + probe_hit, probe_hit, len(cand_faces)))

# ---- 2~6. 取点 / 跳过 / 去重 ----
new = []
stat = {"faces_used": 0, "samples": 0, "skip_near_light": 0, "skip_dedup": 0, "over_cap": 0}
for bi, f in cand_faces:
    n = f["n"]
    hor = np.array([n[0], n[1], 0.0])
    hor /= np.linalg.norm(hor)
    u = np.array([-hor[1], hor[0], 0.0])                 # 面内水平方向 = 面长方向
    cen = f["centroid"]
    proj = (f["pts"] - cen) @ u
    tmin, tmax = float(proj.min()), float(proj.max())
    length = tmax - tmin
    if length < 1.0:
        continue
    stat["faces_used"] += 1
    if length <= STEP:
        ts = [(tmin + tmax) / 2]
    else:
        k = int(math.floor(length / STEP))
        ts = [tmin + STEP * (i + 0.5) for i in range(k)]
    for t in ts:
        P = cen + u * t
        stat["samples"] += 1
        if len(Lpos) and np.min(np.linalg.norm(Lpos - P, axis=1)) < SKIP_R:
            stat["skip_near_light"] += 1
            continue
        Q = P + n * OUT_OFF
        Q = np.array([Q[0], Q[1], f["zmin"] + Z_OFF])    # z 用该面底边 +180（R555 第 4 条）
        if len(Lpos) and np.min(np.linalg.norm(Lpos - Q, axis=1)) < SKIP_R:
            stat["skip_near_light"] += 1
            continue
        if any(np.linalg.norm(Q - q) < DEDUP for q in new):
            stat["skip_dedup"] += 1
            continue
        if len(new) >= CAP:
            stat["over_cap"] += 1
            continue
        new.append(Q)

print("取点样本=%d  因 380u 内有灯跳过=%d  新灯间去重=%d  超上限丢弃=%d  最终新增=%d"
      % (stat["samples"], stat["skip_near_light"], stat["skip_dedup"], stat["over_cap"], len(new)))

# ---- 写文件：只在尾部追加，其余字节不动 ----
TPL = ('\t\t"classname" "light"\n\t\t"origin" "%g %g %g"\n\t\t"_light" "255 245 225 70"\n'
       '\t\t"_lightHDR" "-1 -1 -1 1"\n\t\t"_distance" "350"\n\t\t"spawnflags" "0"\n')
txt = open(BASE, "rb").read().decode("utf-8", "replace")
anchor = txt.rstrip().rstrip("}").rstrip()
out = txt[:len(anchor)] + "\n" + "".join("entity\n{\n" + (TPL % tuple(q)) + "}\n" for q in new) + "}\n"
os.makedirs(OUT_DIR, exist_ok=True)
open(OUT, "w", encoding="utf-8", newline="\n").write(out)
print("已写", OUT, os.path.getsize(OUT), "B")

json.dump({"base": BASE, "area_min": AREA_MIN, "nz_max": NZ_MAX, "step": STEP,
           "skip_r": SKIP_R, "out_off": OUT_OFF, "z_off": Z_OFF, "dedup": DEDUP, "cap": CAP,
           "exposed_faces": len(cand_faces), "probe_blocked": probe_hit,
           "stat": stat, "new_lights": [list(map(lambda v: round(float(v), 2), q)) for q in new]},
          open(os.path.join(OUT_DIR, "face_lights.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("已写 face_lights.json")