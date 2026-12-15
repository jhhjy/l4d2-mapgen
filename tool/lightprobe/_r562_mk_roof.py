# -*- coding: utf-8 -*-
"""R562-2：重做油毡瓦贴图 roof_shingle（512² BGR888，10 mip）

病因（实测，不是猜）
--------------------
现网 roof.vtf：mean 85.6 / std 25.2 / max 127，但强梯度方向直方图在 45~60° 与 120~135°
各有一坨（845 / 975），主峰虽在 90°（横缝），**每块瓦内部还叠了一层周期约 4px 的 45° 斜向细纹**。
屋面 UV 一格 = 409.6u（scale 0.8 × 512），即 1px ≈ 0.8u ≈ 2cm；30m 外 1 屏幕像素 ≈ 4~5cm，
这块 4px 斜纹正好落在"每像素不到 1 个纹"的频段上 → 采样成摩尔纹，观感就是编织竹席的斜条。
另外贴图下半张（行 340~512）是历史遗留的密集乱格，等于每 4.9m 就有一条 1.4m 宽的杂纹带。

新图做法
--------
  512²，8 行瓦 × 每行 8 块，相邻行错半块（stagger 32px），**不含任何斜向细纹**：
  - 瓦色沥青灰，单块瓦之间 ±8 灰度差，整行 ±5 差（破坏"整面一样"）
  - 瓦口（每行底部）5px 暗缝 + 上方 2px 亮棱 → 行距一眼可数
  - 竖缝 2px 暗线（瓦块接缝）
  - 颗粒噪声走平滑（sigma 1.2）而不是逐像素，下采样后不会糊成一片
配合 VMF 把屋面 scale 从 0.8 改成 0.375：
  一格 = 192u = 4.88m，一行 = 512/8 → 24u = 0.61m（要求 0.5~0.8m）
"""
import sys
import numpy as np
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
from _vtf_io import probe, write, lum

SRC = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map\roof.vtf"
OUT = sys.argv[1] if len(sys.argv) > 1 else r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin35\_tex\roof_shingle.vtf"
TARGET_MEAN = 85.6       # = 现网 roof.vtf 实测均值

N = 512
ROWS, COLS = 8, 8
ROW_H = N // ROWS        # 64px
TAB_W = N // COLS        # 64px

def smooth_noise(shape, sigma, rng, amp):
    n = rng.normal(0, 1, shape).astype(np.float32)
    k = int(max(1, sigma * 3))
    g = np.exp(-0.5 * (np.arange(-k, k + 1) / sigma) ** 2); g /= g.sum()
    n = np.apply_along_axis(lambda m: np.convolve(np.pad(m, k, mode="wrap"), g, "valid"), 0, n)
    n = np.apply_along_axis(lambda m: np.convolve(np.pad(m, k, mode="wrap"), g, "valid"), 1, n)
    return amp * n / (np.abs(n).max() + 1e-6)

def build(rng):
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    row = (yy // ROW_H).astype(np.int32)
    rowv = yy - row * ROW_H                       # 行内位置 0..63
    stagger = (row % 2) * (TAB_W // 2)
    colf = ((xx + stagger) % TAB_W)
    tab = ((xx + stagger) // TAB_W).astype(np.int32)

    img = np.full((N, N, 3), 74.0, np.float32)     # 沥青底
    # 单块瓦色调差 + 整行色调差（确定性哈希，不用随机数，保证可复现）
    h = (row * 37 + tab * 91) % 17 - 8
    hr = (row * 13) % 11 - 5
    img += (h + hr)[:, :, None]

    # 瓦口：行底部 5px 暗缝（叠压阴影），上方 2px 亮棱
    shadow = (rowv >= ROW_H - 5).astype(np.float32)
    lip = ((rowv >= ROW_H - 8) & (rowv < ROW_H - 6)).astype(np.float32)
    img *= (1.0 - 0.42 * shadow)[:, :, None]
    img += (22.0 * lip)[:, :, None]

    # 竖缝：每块瓦右侧 2px 暗线
    seam = (colf >= TAB_W - 2).astype(np.float32)
    img *= (1.0 - 0.30 * seam)[:, :, None]

    # 颗粒：细（sigma 1.2，±7）+ 粗（sigma 6，±5，沥青斑）
    fine = smooth_noise((N, N), 1.2, rng, 7.0)
    coarse = smooth_noise((N, N), 6.0, rng, 5.0)
    img += (fine + coarse)[:, :, None]

    img = np.clip(img, 12, 210)
    k = TARGET_MEAN / lum(img).mean()
    img = np.clip(img * k, 12, 210)
    return img

def main():
    rng = np.random.default_rng(562)
    old_rgb, _ = __import__("_vtf_io").read(SRC)
    ol = lum(old_rgb)
    print("旧图: mean=%.1f std=%.1f min=%.0f max=%.0f" % (ol.mean(), ol.std(), ol.min(), ol.max()))
    img = build(rng)
    m = probe(SRC)
    n = write(OUT, img, m)
    l = lum(img)
    print("新图: mean=%.1f std=%.1f min=%.0f max=%.0f" % (l.mean(), l.std(), l.min(), l.max()))

    # 方向性复核：强梯度方向的峰值必须落在 0/90°，45/135 不许成峰
    gy, gx = np.gradient(l)
    mag = np.hypot(gx, gy)
    ang = (np.degrees(np.arctan2(gy, gx)) + 180) % 180
    sel = mag > np.percentile(mag, 88)
    hist, edges = np.histogram(ang[sel], bins=12, range=(0, 180))
    print("  强梯度方向（0=水平边 90=竖直边）：")
    for i in range(12):
        print("     %3d-%3d°  %6d  %s" % (edges[i], edges[i + 1], hist[i], "#" * int(40 * hist[i] / max(1, hist.max()))))
    diag = hist[3] + hist[4] + hist[8] + hist[9]        # 45-75° 与 120-150°
    print("  斜向（45~75/120~150）占比 %.1f%%  ← 旧图同类合计 4,600 / 26,000 ≈ 17.7%%" % (100.0 * diag / hist.sum()))

    # 行距可数性：行均值剖面的主周期必须是 64px
    prof = l.mean(axis=1)
    sp = np.abs(np.fft.rfft(prof - prof.mean()))
    kbest = int(np.argmax(sp[1:]) + 1)
    print("  行均值剖面主周期 = 512/%d = %.1f px（= %.2f m @ scale 0.375）" % (kbest, N / kbest, N / kbest * 0.375 * 0.0254))
    print("写入 %s (%d B)" % (OUT, n))
    from PIL import Image
    Image.fromarray(np.clip(img, 0, 255).astype("uint8")).save(OUT.replace(".vtf", "_preview.png"))
    return 0

if __name__ == "__main__":
    sys.exit(main())
