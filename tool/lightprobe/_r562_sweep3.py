# -*- coding: utf-8 -*-
"""R562-1 第三段：把每种窗格原型定义为 (bot,top) 线性映射，避免全局放大到削顶。
指标：贴图 mean / std、窗区 proxy std、'平顶%'(在削顶阈值 1 luma 内的玻璃像素占比)。
平顶% 高 = 又变成均匀平板，必须压住。
"""
import sys, json
import numpy as np
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import _r562_proxy as P
from _vtf_io import lum

N, CELL, FRAME_W = 512, 128, 19
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
BASE = np.array([255.0, 247.0, 236.0], np.float32)
lu = (xx % CELL) / CELL
lv = (yy % CELL) / CELL
ci = (yy // CELL).astype(np.int32)
cj = (xx // CELL).astype(np.int32)
PLANS = {"B 8/4/2/1/1": [[0,1,2,0],[1,0,0,3],[0,1,0,2],[0,0,1,4]],
         "E 7/3/3/2/1": [[0,2,0,3],[1,0,2,0],[0,3,1,0],[2,0,0,4]],
         "F 6/4/3/2/1": [[0,1,0,3],[0,2,1,0],[3,0,2,0],[1,0,0,4]]}
RANGES = {0: (0.60, 1.00), 1: (0.45, 0.90), 2: (0.08, 0.96), 3: (0.08, 0.90), 4: (0.05, 0.80)}

def phi(k):
    if k == 0:
        d = np.sqrt((lu - 0.70) ** 2 + ((lv - 0.28) * 0.9) ** 2)
        v = 1.00 - 0.55 * lv + 0.10 * np.exp(-(d / 0.28) ** 2)
        return np.clip(np.where(lv > 0.86, 0.05, v), 0, 1)
    if k == 1:
        return np.clip(1.00 - 0.50 * lv + 0.06 * np.sin((lu + lv) * 3.2), 0, 1)
    if k == 2:
        slat = np.sin(lv * CELL / 16.0 * 2 * np.pi) > 0.0
        return np.where(slat, 1.0, 0.06) * (1.0 - 0.05 * lv)
    if k == 3:
        fold = 0.92 + 0.10 * np.sin(lu * 9 * 2 * np.pi)
        return np.where(lu < 0.45, 0.05 * fold, np.clip(1.0 - 0.38 * lv, 0, 1))
    room = np.clip((lu - 0.46) * 14, 0, 1) * np.clip((0.86 - lu) * 14, 0, 1) \
         * np.clip((lv - 0.28) * 14, 0, 1) * np.clip((0.64 - lv) * 14, 0, 1)
    return room

PHI = {k: phi(k) for k in range(5)}

def gain_map(plan):
    g = np.zeros((N, N), np.float32)
    for i in range(4):
        for j in range(4):
            k = plan[i][j]
            sel = (ci == i) & (cj == j)
            bot, top = RANGES[k]
            jit = ((i * 4 + j) * 7 % 13 - 6) * 0.008
            g = np.where(sel, bot + (top - bot) * PHI[k] + jit, g)
    return g

du = np.abs(((xx + FRAME_W / 2) % CELL) - FRAME_W / 2)
dv = np.abs(((yy + FRAME_W / 2) % CELL) - FRAME_W / 2)
FM = (du < FRAME_W / 2) | (dv < FRAME_W / 2)
BEV = ((du > 6.5) & (du < 9.5)) | ((dv > 6.5) & (dv < 9.5))
FCOL = np.array([36.0, 34.0, 32.0], np.float32)

def compose(g, a):
    rgb = BASE[None, None, :] * np.clip(g * a, 0.05, 0.99)[:, :, None]
    rgb = np.where(FM[:, :, None], FCOL, rgb)
    rgb = np.where((FM & BEV)[:, :, None], FCOL * 2.2, rgb)
    return np.clip(rgb, 0, 255)

GEMM = np.linalg.LinAlgError
print("%-12s %5s %6s %6s %7s %6s %7s %6s" % ("配比", "α", "均值", "std", "窗区std", "平顶%", "p10", "p90"))
for name, plan in PLANS.items():
    g = gain_map(plan)
    for target in (154.5, 152.0, 150.0):
        lo, hi = 0.4, 1.6
        for _ in range(34):
            a = (lo + hi) / 2
            if lum(compose(g, a)).mean() < target:
                lo = a
            else:
                hi = a
        a = (lo + hi) / 2
        rgb = compose(g, a); L = lum(rgb)
        pm, ps = P.proxy(L)
        flat = 100.0 * ((L >= 245.5) & (~FM)).sum() / max(1, (~FM).sum())
        print("%-12s %5.2f %6.1f %6.1f %7.1f %6.1f %7.0f %6.0f" % (name, a, L.mean(), L.std(), ps, flat,
              np.percentile(L, 10), np.percentile(L, 90)))
