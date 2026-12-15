# -*- coding: utf-8 -*-
"""点光源辐照度闸门（R554）：只用"人工光"这一项，判断一个视线落点是否真的被打到光。

为什么砍掉太阳和环境项：这两项是全局常数/方向项，在 pin8 的 15 张黑帧落点上也是满值
（实测验证：模型给 28.2 的"地板值"，而实拍只有 6.8–38），它们没有区分力。
真正区分黑帧的是"点光源贡献 ≈ 0"。

输出：每个机位六向的 E_pt 均值/最小值，与实拍 mean 并列，用来定阈值 τ。
用法: python tool/lightprobe/_r554_pt_gate.py <vmf> <tag>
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
TAG = sys.argv[2] if len(sys.argv) > 2 else "pin8"
SHOTS = r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\shots_v6"
BATCH = ["pin8_216_b1", "pin8_216_b2", "pin8_216_b3"]
NAME_RE = re.compile(r"_(-?\d+\.\d+)_(-?\d+\.\d+)_(-?\d+\.\d+)_(.)\.png$")
GW, GH = 12, 7

t0 = time.time()
brushes = R.parse_brushes(VMF)
grid = R.Grid(brushes)
lights = R.parse_lights(VMF)
Lpos = np.array([l[0] for l in lights])
Lcol = np.array([l[1] for l in lights])
Lbri = np.array([l[2] for l in lights]) * 255.0
Lr = np.array([l[3] if l[3] else 20000.0 for l in lights])
print("%s: brush=%d lights=%d" % (TAG, len(brushes), len(lights)))

idx = {}
for b in BATCH:
    for p in glob.glob(os.path.join(SHOTS, b, "*.png")):
        m = NAME_RE.search(os.path.basename(p))
        if m:
            idx[(round(float(m.group(1)), 1), round(float(m.group(2)), 1),
                 round(float(m.group(3)), 1), m.group(4))] = p

rows = []
for b in BATCH:
    jp = os.path.join(SHOTS, b + ".json")
    for c in json.load(open(jp, encoding="utf-8"))["cameras"]:
        key = tuple([round(float(x), 1) for x in c["origin"]] + [c["dir"][0]])
        if key in idx:
            rows.append((c, idx[key]))
print("配对机位 %d" % len(rows))


def shot_pt(cam):
    """返回该机位六向网格射线落点的点光源辐照度列表"""
    o = np.array(cam["origin"], float)
    vals = []
    for (yy, pp) in R.view_rays(o, cam["yaw"], cam["pitch"], 37.5, 23.346, GW, GH):
        d = R.dir_from_yaw_pitch(yy, pp)
        hit = R.ray_hit(grid, o, d, 20000.0)
        if not hit:
            continue
        t, face, bi = hit
        P = o + d * t
        n = grid.brushes[bi]["planes"][face, :3].copy()
        if np.dot(n, d) > 0:
            n = -n
        v = Lpos - P
        dist = np.linalg.norm(v, axis=1)
        fall = np.clip(1.0 - dist / Lr, 0.0, None)
        cost = np.divide(v, dist[:, None], out=np.zeros_like(v), where=dist[:, None] > 1e-6)
        ndl = np.clip(cost @ n, 0.0, None)
        vals.append(float(np.mean(Lcol, axis=1) @ (Lbri * fall * ndl)))
    return vals


out = []
for i, (c, png) in enumerate(rows):
    v = shot_pt(c)
    obs = float(np.asarray(Image.open(png).convert("RGB"), dtype=np.float32).mean())
    out.append({"tag": c["tag"], "dir": c["dir"], "cam": c["origin"],
                "pt_mean": float(np.mean(v)) if v else 0.0,
                "pt_min": float(np.min(v)) if v else 0.0,
                "pt_p10": float(np.percentile(v, 10)) if v else 0.0,
                "obs": obs, "file": os.path.basename(png)})
    if (i + 1) % 20 == 0:
        print("  %d/%d %.1fs" % (i + 1, len(rows), time.time() - t0))

A = np.array([r["pt_mean"] for r in out])
O = np.array([r["obs"] for r in out])
print("\nE_pt 均值分布: p5=%.1f p50=%.1f p95=%.1f" % tuple(np.percentile(A, [5, 50, 95])))
print("Pearson r(E_pt, obs) = %.3f" % np.corrcoef(A, O)[0, 1])
dark = O < 40
for tau in (5, 10, 15, 20, 30, 40):
    pred_dark = A < tau
    tp = int((pred_dark & dark).sum())
    print("  τ=%2d: 判黑 %3d 帧，其中真黑 %2d/%d，误判 %3d"
          % (tau, int(pred_dark.sum()), tp, int(dark.sum()), int((pred_dark & ~dark).sum())))
order = np.argsort(O)[:15]
print("\n最暗 15 帧：obs / pt_mean / pt_min / 文件")
for i in order:
    print("   %6.2f / %7.1f / %7.1f  %s" % (O[i], A[i], out[i]["pt_min"], out[i]["file"]))
json.dump({"tag": TAG, "n": len(out), "rows": out},
          open(os.path.join(os.path.dirname(VMF), "pt_gate_%s.json" % TAG), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("\n已写 pt_gate_%s.json  %.1fs" % (TAG, time.time() - t0))