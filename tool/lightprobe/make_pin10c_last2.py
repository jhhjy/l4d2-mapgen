# -*- coding: utf-8 -*-
"""pin10c：在 pin10b 上把最后 2 台近景不达标机位（D2_05_下 0.767、D4_03_前 0.893）补到 0.90。

规则延续 R555 的灯规格（255 245 225 70 / _distance 350 / 判据半径 380），
只是补点来源换成"该机位近景（≤2000u）里还没被灯盖住的落点热点"。
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import raycast_fast as RF
import raycast_irr as RI

BASE = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin10b\golden_medium_wall_pin10b.vmf"
OUT_DIR = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin10c"
SHOTS = r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\shots_v6"
R, NEAR, VOX, TARGET = 380.0, 2000.0, 400.0, 0.90

BR, cells, cell, bbox, brushes = RF.load(BASE)
Lpos = list(np.array([l[0] for l in RI.parse_lights(BASE)]))
cams = []
for i in range(1, 6):
    p = os.path.join(SHOTS, "pin8_216_b%d.json" % i)
    if os.path.exists(p):
        cams += json.load(open(p, encoding="utf-8"))["cameras"]

targets = {"D2_05_下", "D4_03_前"}
hp_map = {}
for c in cams:
    name = "%s_%s" % (c["tag"], c["dir"])
    if name not in targets:
        continue
    o = np.array(c["origin"], float)
    hp = []
    for (yy, pp) in RI.view_rays(o, c["yaw"], c["pitch"], 37.5, 23.346, 48, 27):
        d = RI.dir_from_yaw_pitch(yy, pp)
        r = RF.cast(BR, cells, cell, o, d)
        if r:
            P = o + d * r[0]
            if np.linalg.norm(P - o) <= NEAR:
                hp.append(P)
    hp_map[name] = np.array(hp)

added = []
LP = np.array(Lpos)
for name, hp in hp_map.items():
    for _ in range(40):
        dmin = np.sqrt(((hp[:, None, :] - LP[None, :, :]) ** 2).sum(axis=2).min(axis=1))
        if added:
            dmin = np.minimum(dmin, np.sqrt(((hp[:, None, :] - np.array(added)[None, :, :]) ** 2)
                                            .sum(axis=2).min(axis=1)))
        fr = float((dmin < R).mean())
        if fr >= 0.95:          # 留 5pp 余量
            break
        un = hp[dmin >= R]
        if len(un) == 0:
            break
        key = np.floor(un / VOX).astype(np.int64)
        codes = key[:, 0] * 1000000 + key[:, 1] * 1000 + key[:, 2]
        uq, inv = np.unique(codes, return_inverse=True)
        sel = un[codes == uq[np.argmax(np.bincount(inv))]]
        P = sel.mean(axis=0)
        Q = np.array([P[0], P[1], P[2] + 150.0])
        added.append(Q)
        print("  %s 补 1 盏 → 预计 lit_frac≈%.3f" % (name, float(((np.minimum(
            np.sqrt(((hp[:, None, :] - np.array(added)[None, :, :]) ** 2).sum(axis=2).min(axis=1)),
            np.sqrt(((hp[:, None, :] - LP[None, :, :]) ** 2).sum(axis=2).min(axis=1)))) < R).mean())))

print("新增 %d 盏" % len(added))
TPL = ('\t\t"classname" "light"\n\t\t"origin" "%g %g %g"\n\t\t"_light" "255 245 225 70"\n'
       '\t\t"_lightHDR" "-1 -1 -1 1"\n\t\t"_distance" "350"\n\t\t"spawnflags" "0"\n')
txt = open(BASE, "rb").read().decode("utf-8", "replace")
anchor = txt.rstrip().rstrip("}").rstrip()
out = txt[:len(anchor)] + "\n" + "".join("entity\n{\n" + (TPL % tuple(q)) + "}\n" for q in added) + "}\n"
os.makedirs(OUT_DIR, exist_ok=True)
p = os.path.join(OUT_DIR, "golden_medium_wall_pin10c.vmf")
open(p, "w", encoding="utf-8", newline="\n").write(out)
print("已写", p, os.path.getsize(p), "B")
json.dump({"added": [list(map(lambda v: round(float(v), 1), q)) for q in added]},
          open(os.path.join(OUT_DIR, "last_two.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)