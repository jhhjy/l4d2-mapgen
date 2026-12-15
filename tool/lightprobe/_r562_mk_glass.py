# -*- coding: utf-8 -*-
"""R562-1 v5：夜窗贴图 window_glass_lit2（格宽 128px / 框宽 19px，同旧图）

前几版的教训（一次记清）：
  v2 改了格节奏（2×2）→ 会让"1.5m 一格"变成 3.2m 一格，属于回归；
  v3/v4 用"整体乘系数"去凑亮均值，把亮格推爆/削平（std 掉到 5）；
  v4 还把增益夹在 1.05，缩放 4.3 倍后全饱和。
本版：**先定格型与增益表，让它们自己把均值落在旧图附近，不做全局缩放**。
  16 格 = 亮房×6 / 普通亮×3 / 百叶×3 / 窗帘×2 / 暗房×2（暗格只占 1/8，均值掉不下去）
  BASE 240 → 最亮玻璃 240（不削顶），最暗玻璃 0.20×240 = 48。
"""
import sys
import numpy as np
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
from _vtf_io import probe, write, lum

SRC = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map\window_glass_lit.vtf"
OUT = sys.argv[1] if len(sys.argv) > 1 else r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin35\_tex\window_glass_lit2.vtf"
N, CELL, FRAME_W = 512, 128, 19
BASE = np.array([240.0, 210.0, 163.0], np.float32)
# 0 亮房 1 普通亮 2 百叶 3 窗帘 4 暗房
PLAN = [[0, 2, 4, 3],
        [2, 1, 3, 0],
        [4, 0, 1, 2],
        [3, 0, 2, 1]]
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)

def smooth_noise(shape, sigma, rng, amp):
    n = rng.normal(0, 1, shape).astype(np.float32)
    k = int(max(1, sigma * 3))
    g = np.exp(-0.5 * (np.arange(-k, k + 1) / sigma) ** 2); g /= g.sum()
    n = np.apply_along_axis(lambda m: np.convolve(np.pad(m, k, mode="wrap"), g, "valid"), 0, n)
    n = np.apply_along_axis(lambda m: np.convolve(np.pad(m, k, mode="wrap"), g, "valid"), 1, n)
    return amp * n / (np.abs(n).max() + 1e-6)

def build(rng):
    lu = (xx % CELL) / CELL
    lv = (yy % CELL) / CELL
    ci = (yy // CELL).astype(np.int32)
    cj = (xx // CELL).astype(np.int32)
    g = np.zeros((N, N), np.float32)
    for i in range(4):
        for j in range(4):
            kind = PLAN[i][j]
            sel = (ci == i) & (cj == j)
            jit = ((i * 4 + j) * 7 % 13 - 6) * 0.007       # 每格 ±0.042 的亮度抖动
            if kind == 0:                                  # 亮房
                v = 1.00 - 0.26 * lv
                d = np.sqrt((lu - 0.70) ** 2 + ((lv - 0.28) * 0.9) ** 2)
                v = v + 0.14 * np.exp(-(d / 0.28) ** 2)
                v = np.where(lv > 0.84, 0.20, v)           # 窗台/家具剪影
            elif kind == 1:                                # 普通亮房
                v = 0.88 - 0.24 * lv + 0.05 * np.sin((lu + lv) * 3.2)
            elif kind == 2:                                # 百叶
                slat = np.sin(lv * CELL / 16.0 * 2 * np.pi) > 0.0
                v = np.where(slat, 0.94, 0.30) * (1.00 - 0.06 * lv)
            elif kind == 3:                                # 半拉窗帘
                fold = 0.92 + 0.10 * np.sin(lu * 9 * 2 * np.pi)
                v = np.where(lu < 0.45, 0.18 * fold, 0.99 - 0.18 * lv)
            else:                                          # 暗房
                room = np.clip((lu - 0.46) * 14, 0, 1) * np.clip((0.86 - lu) * 14, 0, 1) \
                     * np.clip((lv - 0.28) * 14, 0, 1) * np.clip((0.64 - lv) * 14, 0, 1)
                v = 0.20 + 0.72 * room
            g = np.where(sel, v + jit, g)
    g = np.clip(g, 0.18, 1.02)
    rgb = BASE[None, None, :] * g[:, :, None]
    rgb = rgb + (smooth_noise((N, N), 2.0, rng, 4.5) + smooth_noise((N, N), 0.9, rng, 2.0))[:, :, None]
    # 窗棂：19px，暗暖灰 + 一条 3px 棱高光（沿用旧图宽度）
    du = np.abs(((xx + FRAME_W / 2) % CELL) - FRAME_W / 2)
    dv = np.abs(((yy + FRAME_W / 2) % CELL) - FRAME_W / 2)
    fm = (du < FRAME_W / 2) | (dv < FRAME_W / 2)
    bevel = ((du > 6.5) & (du < 9.5)) | ((dv > 6.5) & (dv < 9.5))
    rgb = np.where(fm[:, :, None], np.array([46, 43, 40], np.float32), rgb)
    rgb = np.where((fm & bevel)[:, :, None], np.array([96, 88, 77], np.float32), rgb)
    return np.clip(rgb, 0, 255), fm

def main():
    rng = np.random.default_rng(562)
    m = probe(SRC)
    old_rgb, _ = __import__("_vtf_io").read(SRC)
    ol = lum(old_rgb)
    rgb, fm = build(rng)
    n = write(OUT, rgb, m)
    l = lum(rgb)
    print("旧图: mean=%.1f std=%.1f" % (ol.mean(), ol.std()))
    print("新图: mean=%.1f std=%.1f  p10=%.0f p50=%.0f p90=%.0f max=%.0f" % (
        l.mean(), l.std(), np.percentile(l, 10), np.percentile(l, 50), np.percentile(l, 90), l.max()))
    print("  窗棂 %.1f%% / 发光 %.1f%%  （旧图同类：27.5%% / 72.5%%）" % (fm.mean() * 100, 100 - fm.mean() * 100))
    for k, nm in enumerate(("亮房", "普通亮", "百叶", "窗帘", "暗房")):
        sel = np.zeros((N, N), bool)
        for i in range(4):
            for j in range(4):
                if PLAN[i][j] == k:
                    sel[i * CELL:(i + 1) * CELL, j * CELL:(j + 1) * CELL] = True
        core = np.zeros((N, N), bool); core[6:-6, 6:-6] = True
        mm = sel & ~fm & core
        print("  格型%d %-4s mean %5.1f std %5.1f  面积占比 %.1f%%" % (k, nm, l[mm].mean(), l[mm].std(), 100.0 * mm.sum() / (~fm).sum()))
    print("写入 %s (%d B)" % (OUT, n))
    from PIL import Image
    Image.fromarray(rgb.astype("uint8")).save(OUT.replace(".vtf", "_preview.png"))

if __name__ == "__main__":
    main()
