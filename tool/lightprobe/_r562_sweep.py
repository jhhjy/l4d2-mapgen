# -*- coding: utf-8 -*-
"""R562-1 扫描：格型配比 × 全局增益，目标 = 贴图均值锁 154.5 的前提下窗区 std 最大。
评分用 _r562_proxy（696 面真实 UV 采样，面积加权），与验收口径一致。
"""
import sys
import numpy as np
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import _r562_proxy as P
from _vtf_io import lum

N, CELL, FRAME_W = 512, 128, 19
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
BASE = np.array([240.0, 210.0, 163.0], np.float32)
PLANS = {
    "A 6亮/3常/3叶/2帘/2暗": [[0, 2, 4, 3], [2, 1, 3, 0], [4, 0, 1, 2], [3, 0, 2, 1]],
    "B 8亮/4常/2叶/1帘/1暗": [[0, 1, 2, 0], [1, 0, 0, 3], [0, 1, 0, 2], [0, 0, 1, 4]],
    "C 5亮/3常/4叶/3帘/1暗": [[0, 2, 3, 2], [2, 1, 2, 0], [3, 3, 1, 2], [0, 0, 3, 4]],
    "D 4亮/4常/4叶/2帘/2暗": [[0, 1, 2, 3], [2, 3, 0, 1], [1, 0, 3, 2], [4, 2, 1, 4]],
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
                v = 1.00 - 0.26 * lv
                d = np.sqrt((lu - 0.70) ** 2 + ((lv - 0.28) * 0.9) ** 2)
                v = v + 0.14 * np.exp(-(d / 0.28) ** 2)
                v = np.where(lv > 0.84, 0.20, v)
            elif k == 1:
                v = 0.88 - 0.24 * lv + 0.05 * np.sin((lu + lv) * 3.2)
            elif k == 2:
                slat = np.sin(lv * CELL / 16.0 * 2 * np.pi) > 0.0
                v = np.where(slat, 0.94, blind_lo) * (1.00 - 0.06 * lv)
            elif k == 3:
                fold = 0.92 + 0.10 * np.sin(lu * 9 * 2 * np.pi)
                v = np.where(lu < 0.45, 0.16 * fold, 0.99 - 0.18 * lv)
            else:
                room = np.clip((lu - 0.46) * 14, 0, 1) * np.clip((0.86 - lu) * 14, 0, 1) \
                     * np.clip((lv - 0.28) * 14, 0, 1) * np.clip((0.64 - lv) * 14, 0, 1)
                v = dark + 0.72 * room
            g = np.where(sel, v + jit, g)
    return np.clip(g, 0.10, 1.02)

du = np.abs(((xx + FRAME_W / 2) % CELL) - FRAME_W / 2)
dv = np.abs(((yy + FRAME_W / 2) % CELL) - FRAME_W / 2)
FM = (du < FRAME_W / 2) | (dv < FRAME_W / 2)
BEV = ((du > 6.5) & (du < 9.5)) | ((dv > 6.5) & (dv < 9.5))

def compose(g, s):
    rgb = BASE[None, None, :] * np.clip(g * s, 0, 1.05)[:, :, None]
    rgb = np.where(FM[:, :, None], np.array([46, 43, 40], np.float32), rgb)
    rgb = np.where((FM & BEV)[:, :, None], np.array([96, 88, 77], np.float32), rgb)
    return np.clip(rgb, 0, 255)

print("%-24s %5s %6s %6s %6s %7s %6s" % ("配比/暗房/叶片底", "缩放", "均值", "贴图std", "窗区std", "窗区mean", "削顶%"))
best = None
for name, plan in PLANS.items():
    for dark in (0.20, 0.12):
        for blo in (0.30, 0.20):
            g = gain_map(plan, dark, blo)
            lo, hi = 0.5, 4.0
            for _ in range(28):
                s = (lo + hi) / 2
                rgb = compose(g, s)
                m = lum(rgb).mean()
                if m < 154.5:
                    lo = s
                else:
                    hi = s
            rgb = compose(g, (lo + hi) / 2)
            L = lum(rgb)
            pm, ps = P.proxy(L)
            clip = 100.0 * (L >= 250).mean()
            tag = "%s/暗%.2f/叶%.2f" % (name.split()[0], dark, blo)
            print("%-24s %5.2f %6.1f %6.1f %6.1f %7.1f %6.2f" % (tag, (lo + hi) / 2, L.mean(), L.std(), ps, pm, clip))
            key = ps - 3.0 * clip
            if best is None or key > best[0]:
                best = (key, tag, plan, dark, blo, (lo + hi) / 2)
print("\n最佳：%s  缩放 %.3f" % (best[1], best[5]))
import json
json.dump({"tag": best[1], "plan": best[2], "dark": best[3], "blind_lo": best[4], "scale": best[5]},
          open(r"D:\L4D2_Work\repo\tool\lightprobe\_r562_best.json", "w", encoding="utf-8"), ensure_ascii=False)
