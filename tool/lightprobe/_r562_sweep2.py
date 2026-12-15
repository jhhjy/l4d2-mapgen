# -*- coding: utf-8 -*-
"""R562-1 扫描第二段：提升玻璃峰值亮度（BASE），让"亮芯/暗房"双峰真正拉开，
在**保持整体均值 154.5 不变**（=渲染亮度与 pin34 持平）的条件下最大化窗区 std。
"""
import sys, json
import numpy as np
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import _r562_proxy as P
from _vtf_io import lum

N, CELL, FRAME_W = 512, 128, 19
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
BASES = {"旧档(240,210,163)": (240, 210, 163), "暖白(255,236,205)": (255, 236, 205), "准白(255,247,236)": (255, 247, 236)}
PLANS = {
    "B 8亮/4常/2叶/1帘/1暗": [[0, 1, 2, 0], [1, 0, 0, 3], [0, 1, 0, 2], [0, 0, 1, 4]],
    "E 7亮/3常/3叶/2帘/1暗": [[0, 2, 0, 3], [1, 0, 2, 0], [0, 3, 1, 0], [2, 0, 0, 4]],
    "F 6亮/4常/3叶/2帘/1暗": [[0, 1, 0, 3], [0, 2, 1, 0], [3, 0, 2, 0], [1, 0, 0, 4]],
}

def gain_map(plan, dark, blind_lo):
    lu = (xx % CELL) / CELL
    lv = (yy % CELL) / CELL
    ci = (yy // CELL).astype(np.int32)
    cj = (xx // CELL).astype(np.int32)
    g = np.zeros((N, N), np.float32)
    for i in range(4):
        for j in range(4):
            k = plan[i][j]
            sel = (ci == i) & (cj == j)
            jit = ((i * 4 + j) * 7 % 13 - 6) * 0.007
            if k == 0:
                v = 1.00 - 0.24 * lv
                d = np.sqrt((lu - 0.70) ** 2 + ((lv - 0.28) * 0.9) ** 2)
                v = v + 0.12 * np.exp(-(d / 0.28) ** 2)
                v = np.where(lv > 0.84, 0.16, v)
            elif k == 1:
                v = 0.86 - 0.24 * lv + 0.05 * np.sin((lu + lv) * 3.2)
            elif k == 2:
                slat = np.sin(lv * CELL / 16.0 * 2 * np.pi) > 0.0
                v = np.where(slat, 0.94, blind_lo) * (1.00 - 0.06 * lv)
            elif k == 3:
                fold = 0.92 + 0.10 * np.sin(lu * 9 * 2 * np.pi)
                v = np.where(lu < 0.45, 0.14 * fold, 0.99 - 0.16 * lv)
            else:
                room = np.clip((lu - 0.46) * 14, 0, 1) * np.clip((0.86 - lu) * 14, 0, 1) \
                     * np.clip((lv - 0.28) * 14, 0, 1) * np.clip((0.64 - lv) * 14, 0, 1)
                v = dark + 0.80 * room
            g = np.where(sel, v + jit, g)
    return np.clip(g, 0.10, 1.0)

du = np.abs(((xx + FRAME_W / 2) % CELL) - FRAME_W / 2)
dv = np.abs(((yy + FRAME_W / 2) % CELL) - FRAME_W / 2)
FM = (du < FRAME_W / 2) | (dv < FRAME_W / 2)
BEV = ((du > 6.5) & (du < 9.5)) | ((dv > 6.5) & (dv < 9.5))

def compose(g, s, base, fcol):
    rgb = np.asarray(base, np.float32)[None, None, :] * np.clip(g * s, 0, 1.0)[:, :, None]
    rgb = np.where(FM[:, :, None], np.asarray(fcol, np.float32), rgb)
    rgb = np.where((FM & BEV)[:, :, None], np.asarray(fcol, np.float32) * 2.1, rgb)
    return np.clip(rgb, 0, 255)

print("%-22s %-18s %5s %5s %6s %6s %7s %6s %6s" % ("方案", "BASE", "框", "缩放", "均值", "std", "窗区std", "p10", "p90"))
best = None
for bname, base in BASES.items():
    for fcol, ftag in (((46, 43, 40), 46), ((34, 32, 30), 34)):
        for name, plan in PLANS.items():
            for dark in (0.10, 0.18):
                g = gain_map(plan, dark, 0.18)
                lo, hi = 0.3, 3.0
                for _ in range(30):
                    s = (lo + hi) / 2
                    rgb = compose(g, s, base, fcol)
                    if lum(rgb).mean() < 154.5:
                        lo = s
                    else:
                        hi = s
                s = (lo + hi) / 2
                rgb = compose(g, s, base, fcol)
                L = lum(rgb)
                pm, ps = P.proxy(L)
                sat = 100.0 * (L >= 252).mean()
                print("%-22s %-18s %5d %5.2f %6.1f %6.1f %7.1f %6.0f %6.0f  sat=%.1f%%" % (
                    name.split()[0] + "/暗%.2f" % dark, bname, ftag, s, L.mean(), L.std(), ps,
                    np.percentile(L, 10), np.percentile(L, 90), sat))
                key = ps - 4.0 * sat - 1.5 * (ftag < 40)
                if best is None or key > best[0]:
                    best = (key, bname, base, fcol, ftag, name, plan, dark, s, ps)
b = best
print("\n最佳：%s / %s / 框%d / 缩放 %.3f / 窗区std %.1f" % (b[5], b[1], b[4], b[8], b[9]))
json.dump({"base": list(b[2]), "fcol": list(b[3]), "ftag": b[4], "plan_name": b[5], "plan": b[6],
           "dark": b[7], "scale": b[8], "proxy_std": b[9]},
          open(r"D:\L4D2_Work\repo\tool\lightprobe\_r562_best.json", "w", encoding="utf-8"), ensure_ascii=False)
