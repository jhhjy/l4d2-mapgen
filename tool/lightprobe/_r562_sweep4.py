# -*- coding: utf-8 -*-
"""R562-1 第四段：α 扫描给出 (mean, std, 平顶%) 的整条权衡曲线，避免"锁均值把亮格压成平板"。
平顶% 定义：玻璃像素中亮度 >= (峰值-2) 的占比 —— 这些都是"看起来均匀发光"的面积。
"""
import sys
import numpy as np
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import _r562_proxy as P
from _vtf_io import lum
import _r562_sweep3 as S3   # 复用 PHI / 配比 / 合成

N, CELL = 512, 128
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
lu = (xx % CELL) / CELL
lv = (yy % CELL) / CELL
ci = (yy // CELL).astype(np.int32)
cj = (xx // CELL).astype(np.int32)
BASE = np.array([255.0, 247.0, 236.0], np.float32)
RANGES = {0: (0.58, 1.00), 1: (0.45, 0.88), 2: (0.08, 0.96), 3: (0.08, 0.88), 4: (0.05, 0.78)}
PLAN = {"E": [[0,2,0,3],[1,0,2,0],[0,3,1,0],[2,0,0,4]],
        "F": [[0,1,0,3],[0,2,1,0],[3,0,2,0],[1,0,0,4]]}

def phi(k, lu, lv):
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
    return np.clip((lu - 0.46) * 14, 0, 1) * np.clip((0.86 - lu) * 14, 0, 1) \
         * np.clip((lv - 0.28) * 14, 0, 1) * np.clip((0.64 - lv) * 14, 0, 1)

du = np.abs(((xx + 19 / 2) % CELL) - 19 / 2)
dv = np.abs(((yy + 19 / 2) % CELL) - 19 / 2)
FM = (du < 9.5) | (dv < 9.5)
BEV = ((du > 6.5) & (du < 9.5)) | ((dv > 6.5) & (dv < 9.5))

def gain_map(plan):
    g = np.zeros((N, N), np.float32)
    for i in range(4):
        for j in range(4):
            k = plan[i][j]
            bot, top = RANGES[k]
            g = np.where((ci == i) & (cj == j), bot + (top - bot) * phi(k, lu, lv)
                         + ((i * 4 + j) * 7 % 13 - 6) * 0.008, g)
    return g

def compose(g, a, fcol=(36.0, 34.0, 32.0)):
    rgb = BASE[None, None, :] * np.clip(g * a, 0.05, 0.99)[:, :, None]
    F = np.asarray(fcol, np.float32)
    rgb = np.where(FM[:, :, None], F, rgb)
    rgb = np.where((FM & BEV)[:, :, None], F * 2.2, rgb)
    return np.clip(rgb, 0, 255)

print("%-3s %5s %6s %6s %7s %7s %6s %6s" % ("配比", "α", "均值", "std", "窗区std", "平顶%", "p10", "p90"))
for pname, plan in PLAN.items():
    g = gain_map(plan)
    for a in [0.95, 1.00, 1.05, 1.08, 1.10, 1.12, 1.15, 1.20, 1.25]:
        rgb = compose(g, a); L = lum(rgb)
        pm, ps = P.proxy(L)
        peak = float(L[~FM].max())
        flat = 100.0 * float(((L >= peak - 2.0) & (~FM)).sum()) / float((~FM).sum())
        print("%-3s %5.2f %6.1f %6.1f %7.1f %7.1f %6.0f %6.0f" % (pname, a, L.mean(), L.std(), ps, flat,
              np.percentile(L, 10), np.percentile(L, 90)))
