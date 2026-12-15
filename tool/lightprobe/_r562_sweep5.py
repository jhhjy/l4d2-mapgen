# -*- coding: utf-8 -*-
"""R562-1 第五段（定版）：把亮房/常亮的内梯度改陡（上沿窄、中段下压），
在同样均值下把"平顶面积"压到最小，然后跑细网格选点。
"""
import sys, json
import numpy as np
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import _r562_proxy as P
from _vtf_io import lum

N, CELL = 512, 128
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
lu = (xx % CELL) / CELL
lv = (yy % CELL) / CELL
ci = (yy // CELL).astype(np.int32)
cj = (xx // CELL).astype(np.int32)
BASE = np.array([255.0, 247.0, 236.0], np.float32)

def phi(k):
    if k == 0:                                     # 亮房：窗顶一窄条最亮，往下迅速变暗，底沿窗台暗压
        d = np.sqrt((lu - 0.68) ** 2 + ((lv - 0.30) * 0.9) ** 2)
        v = (1.00 - 0.70 * lv ** 0.75) + 0.10 * np.exp(-(d / 0.30) ** 2)
        return np.clip(np.where(lv > 0.84, 0.06, v), 0, 1)
    if k == 1:                                     # 常亮：均匀偏上，轻微竖向衰减
        return np.clip(1.00 - 0.62 * lv ** 0.8 + 0.05 * np.sin((lu + lv) * 3.2), 0, 1)
    if k == 2:                                     # 百叶：水平叶片
        slat = np.sin(lv * CELL / 16.0 * 2 * np.pi) > 0.0
        return np.where(slat, 1.0, 0.06) * (1.0 - 0.05 * lv)
    if k == 3:                                     # 窗帘：左侧厚布暗，右侧缝透光
        fold = 0.92 + 0.10 * np.sin(lu * 9 * 2 * np.pi)
        return np.where(lu < 0.45, 0.05 * fold, np.clip(1.0 - 0.38 * lv, 0, 1))
    return np.clip((lu - 0.46) * 14, 0, 1) * np.clip((0.86 - lu) * 14, 0, 1) \
         * np.clip((lv - 0.28) * 14, 0, 1) * np.clip((0.64 - lv) * 14, 0, 1)

PHI = {k: phi(k) for k in range(5)}
RANGES = {0: (0.50, 1.00), 1: (0.40, 0.88), 2: (0.08, 0.96), 3: (0.08, 0.86), 4: (0.05, 0.80)}
PLANS = {"E": [[0,2,0,3],[1,0,2,0],[0,3,1,0],[2,0,0,4]],
         "F": [[0,1,0,3],[0,2,1,0],[3,0,2,0],[1,0,0,4]]}

du = np.abs(((xx + 9.5) % CELL) - 9.5)
dv = np.abs(((yy + 9.5) % CELL) - 9.5)
FM = (du < 9.5) | (dv < 9.5)
BEV = ((du > 6.5) & (du < 9.5)) | ((dv > 6.5) & (dv < 9.5))

def gain_map(plan):
    g = np.zeros((N, N), np.float32)
    for i in range(4):
        for j in range(4):
            k = plan[i][j]; bot, top = RANGES[k]
            g = np.where((ci == i) & (cj == j), bot + (top - bot) * PHI[k]
                         + ((i * 4 + j) * 7 % 13 - 6) * 0.008, g)
    return g

def compose(g, a):
    rgb = BASE[None, None, :] * np.clip(g * a, 0.05, 0.99)[:, :, None]
    F = np.array([36.0, 34.0, 32.0], np.float32)
    rgb = np.where(FM[:, :, None], F, rgb)
    rgb = np.where((FM & BEV)[:, :, None], F * 2.2, rgb)
    return np.clip(rgb, 0, 255)

print("%-2s %5s %6s %6s %7s %7s %6s" % ("配", "α", "均值", "std", "窗区std", "平顶%", "p90"))
rows = []
for pname, plan in PLANS.items():
    g = gain_map(plan)
    for a in [1.00,1.02,1.04,1.06,1.08,1.10,1.12,1.14,1.16,1.18,1.20]:
        rgb = compose(g, a); L = lum(rgb)
        pm, ps = P.proxy(L)
        peak = float(L[~FM].max())
        flat = 100.0 * float(((L >= peak - 2.0) & (~FM)).sum()) / float((~FM).sum())
        print("%-2s %5.2f %6.1f %6.1f %7.1f %7.1f %6.0f" % (pname, a, L.mean(), L.std(), ps, flat,
              np.percentile(L, 90)))
        rows.append((ps, flat, L.mean(), a, pname))
# 选点：平顶<=10%，均值尽量接近 150（不锁死 154.5，避免平板）
cand = [r for r in rows if r[1] <= 10.0 and 145.0 <= r[2] <= 154.5]
best = max(cand, key=lambda r: r[0]) if cand else max(rows, key=lambda r: r[0])
print("\n选定：配比 %s α=%.2f mean=%.1f 窗区std=%.1f 平顶=%.1f%%" % (best[4], best[3], best[2], best[0], best[1]))
json.dump({"plan": PLANS[best[4]], "plan_name": best[4], "alpha": best[3], "ranges": RANGES,
           "base": list(BASE), "frame": [36.0, 34.0, 32.0]},
          open("_r562_final_cfg.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
