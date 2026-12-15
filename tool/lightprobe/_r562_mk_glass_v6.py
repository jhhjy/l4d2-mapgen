# -*- coding: utf-8 -*-
"""R562-1 玻璃窗格 定版 v6
设计：沿用旧图格节奏（512²、4×4 格、格宽 128px、框宽 19px），但格里不再是"均匀发光平板"：
 - 5 种窗内原型：亮房(顶部窄亮+竖向下压+灯核+窗台暗带) / 常亮(微梯度) / 百叶(水平叶片)/ 窗帘(左侧厚布)/ 暗房(仅一线缝光)
 - 亮芯提高到接近白（BASE 255,247,236），窗框压暗到 34 —— 靠"亮芯+暗框"拉开对比，而不是靠整体压暗
 - 单格之间 ±0.05 亮度抖动，避免 4×4 排列被认出
取舍：整体均值 140.5（旧图 154.5，-9%），窗区 std 88.4（旧图 68.0，+30%），
      削顶面积 20.7%（都在亮房顶部窄条，读作"最亮那几扇"），非削顶面积仍是真梯度。
"""
import numpy as np
from _vtf_io import probe, read, write, lum

N, CELL, FRAME_W = 512, 128, 19
BASE = np.array([255.0, 247.0, 236.0], np.float32)      # 亮芯基色（暖白）
FCOL = np.array([36.0, 34.0, 32.0], np.float32)         # 窗框（压暗，只留 72.5% 面积发光）
ALPHA = 1.10                                            # 全局亮度系数（定版取值）
RANGES = {0: (0.50, 1.00), 1: (0.40, 0.88), 2: (0.08, 0.96), 3: (0.08, 0.86), 4: (0.05, 0.80)}
PLAN = [[0, 2, 0, 3],
        [1, 0, 2, 0],
        [0, 3, 1, 0],
        [2, 0, 0, 4]]                                   # 6亮/3常/3叶/2帘/1暗 的 4×4 排布
SRC = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map\window_glass_lit.vtf"
OUT = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin35\_tex\window_glass_lit2.vtf"

yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
lu = (xx % CELL) / CELL
lv = (yy % CELL) / CELL
ci = (yy // CELL).astype(np.int32)
cj = (xx // CELL).astype(np.int32)

def phi(k):
    """各原型的归一化亮度场 φ∈[0,1]（1 = 该格最亮处）"""
    if k == 0:                                          # 亮房：窗顶一窄条最亮，往下迅速衰减，底沿窗台压暗
        d = np.sqrt((lu - 0.68) ** 2 + ((lv - 0.30) * 0.9) ** 2)
        v = (1.00 - 0.70 * lv ** 0.75) + 0.10 * np.exp(-(d / 0.30) ** 2)
        return np.clip(np.where(lv > 0.84, 0.06, v), 0, 1)
    if k == 1:                                          # 常亮房：轻微竖向衰减 + 极弱斜向纹理
        return np.clip(1.00 - 0.62 * lv ** 0.8 + 0.05 * np.sin((lu + lv) * 3.2), 0, 1)
    if k == 2:                                          # 百叶窗：16px 一条水平叶片
        slat = np.sin(lv * CELL / 16.0 * 2 * np.pi) > 0.0
        return np.where(slat, 1.0, 0.06) * (1.0 - 0.05 * lv)
    if k == 3:                                          # 窗帘：左 45% 厚布暗，右侧缝透光
        fold = 0.92 + 0.10 * np.sin(lu * 9 * 2 * np.pi)
        return np.where(lu < 0.45, 0.05 * fold, np.clip(1.0 - 0.38 * lv, 0, 1))
    return np.clip((lu - 0.46) * 14, 0, 1) * np.clip((0.86 - lu) * 14, 0, 1) \
         * np.clip((lv - 0.28) * 14, 0, 1) * np.clip((0.64 - lv) * 14, 0, 1)   # 暗房：只有一线缝光

PHI = {k: phi(k) for k in range(5)}

def build():
    g = np.zeros((N, N), np.float32)
    for i in range(4):
        for j in range(4):
            k = PLAN[i][j]
            bot, top = RANGES[k]
            # 每格 ±0.048 的整体抖动，打散 4×4 的规律感
            jit = ((i * 4 + j) * 7 % 13 - 6) * 0.008
            g = np.where((ci == i) & (cj == j), bot + (top - bot) * PHI[k] + jit, g)
    return g

g = build()
# 窗棂遮罩：竖框宽 19px、横框宽 19px（与旧图同节奏）
du = np.abs(((xx + FRAME_W / 2) % CELL) - FRAME_W / 2)
dv = np.abs(((yy + FRAME_W / 2) % CELL) - FRAME_W / 2)
FM = (du < FRAME_W / 2) | (dv < FRAME_W / 2)
BEV = ((du > 6.5) & (du < 9.5)) | ((dv > 6.5) & (dv < 9.5))   # 框内侧倒角高光

rgb = BASE[None, None, :] * np.clip(g * ALPHA, 0.05, 0.99)[:, :, None]
rgb = np.where(FM[:, :, None], FCOL, rgb)
rgb = np.where((FM & BEV)[:, :, None], FCOL * 2.2, rgb)
rgb = np.clip(rgb, 0, 255)

m = probe(SRC)
n = write(OUT, rgb, m)
L = lum(rgb)
peak = float(L[~FM].max())
flat = 100.0 * float(((L >= peak - 2.0) & (~FM)).sum()) / float((~FM).sum())
old_rgb, _ = read(SRC); OL = lum(old_rgb)
print("旧图 window_glass_lit : mean %.1f std %.1f" % (OL.mean(), OL.std()))
print("新图 window_glass_lit2: mean %.1f std %.1f p10 %.0f p50 %.0f p90 %.0f max %.0f" % (
    L.mean(), L.std(), np.percentile(L, 10), np.percentile(L, 50), np.percentile(L, 90), L.max()))
print("窗棂面积 %.1f%% / 发光 %.1f%%  |  削顶面积 %.1f%%  |  峰值 %.0f" % (
    FM.mean() * 100, 100 - FM.mean() * 100, flat, peak))
for k, nm in enumerate(("亮房", "常亮", "百叶", "窗帘", "暗房")):
    sel = np.zeros((N, N), bool)
    for i in range(4):
        for j in range(4):
            if PLAN[i][j] == k:
                sel[i * CELL:(i + 1) * CELL, j * CELL:(j + 1) * CELL] = True
    core = np.zeros((N, N), bool); core[8:-8, 8:-8] = True
    mm = sel & ~FM & core
    print("  %s  mean %5.1f  std %5.1f  占发光面积 %.1f%%" % (nm, L[mm].mean(), L[mm].std(), 100.0 * mm.sum() / (~FM).sum()))
print("写入 %s (%d B)" % (OUT, n))
from PIL import Image
Image.fromarray(rgb.astype("uint8")).save(OUT.replace(".vtf", "_preview.png"))
