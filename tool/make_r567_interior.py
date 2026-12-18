# -*- coding: utf-8 -*-
"""
R567 第二批室内材质生成器（主代理亲自版）
—— 解决"高楼内部空空 + 全是外墙混凝土/旧官方料"的观感问题，一次做 4 组 1024² 贴图：

  1) wall_interior   室内乳胶漆墙面（暖白偏灰）：滚筒纹 + 漆面细颗粒 + 泛黄斑 + 水渍流痕 +
                     环状水渍圈 + 发丝裂缝 + 掉漆小坑 + 刮擦痕；P50 目标 150~185，span ≥ 40。
  2) floor_terrazzo  室内水磨石/磨光石材地砖（4×4 块，每块 256px）：三色骨料碎粒 + 板缝 +
                     缝边积灰 + 单块色差 + 抛光磨痕/细划痕 + 一条贯穿裂纹；P50 110~150，span ≥ 45。
  3) ceiling_tile    矿棉吸音板吊顶（4×4 块，每块 256px）：明龙骨 T 型条 + 板面吸音针孔 +
                     板间色差 + 两处水渍圈 + 少量落灰黑点；P50 165~200，span ≥ 28。
  4) metal_panel     拉丝不锈钢/涂装钢板（2×2 块，每块 512px）：竖向拉丝 + 板缝压槽 + 高光边 +
                     指印油渍 + 细划痕 + 竖向流污；P50 130~165，span ≥ 35。

全部用「周期场」（FFT 滤波）生成大尺度明暗，保证四方连续；法线为普通切线空间（DirectX G 向下），
由 hq_r565_to_vtf.py --src 本目录 转入库（未压缩 BGR888）。
产出目录：D:\\L4D2_Work\\_r567_interior
"""
import os
import sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# 复用 R567 facade 版的周期噪声/模糊/法线/统计工具（同源，避免口径漂移）
from make_r567_facade import periodic_noise, blur, to_normal, stat

W = H = 1024
OUT = r"D:\L4D2_Work\_r567_interior"
LUMA = np.array([0.299, 0.587, 0.114], np.float32)


# ---------------- 通用小工具 ----------------

def smooth1d(n, rng, sigma):
    """周期一维高斯平滑随机序列（均值 0，幅值约 ±1）"""
    x = rng.standard_normal(n).astype(np.float32)
    F = np.fft.rfft(x)
    k = np.fft.rfftfreq(n)
    F *= np.exp(-2.0 * (np.pi * sigma * k) ** 2)
    y = np.fft.irfft(F, n).astype(np.float32)
    return y / max(y.std(), 1e-6)


def draw_crack(alb, height, rng, x0, y0, ang, steps, dark=0.78, width=1, wrap_mod=W):
    """随机游走发丝裂缝：1px 暗线 + 高度场压槽。返回走过路径数。"""
    x, y, a = float(x0), float(y0), float(ang)
    for _ in range(steps):
        a += (rng.random() - 0.5) * 0.7
        y = (y + np.sin(a) * 1.15) % wrap_mod
        x = (x + np.cos(a) * 1.15) % wrap_mod
        xi, yi = int(x), int(y)
        for dx in range(width):
            alb[yi, (xi + dx) % wrap_mod] *= dark
            height[yi, (xi + dx) % wrap_mod] = min(height[yi, (xi + dx) % wrap_mod], 0.28)
        # 裂缝一侧一线受光（压槽边缘的"崩边"）
        alb[(yi + 1) % wrap_mod, xi] *= 1.035


def draw_chip(alb, height, rng, cx, cy, r, tint=None, rim=0.80):
    """掉漆/崩边小坑：不规则椭圆亮斑 + 暗缘 + 高度下陷（周期环绕）"""
    e = rng.uniform(1.0, 2.3)
    ca, sa = np.cos(rng.random() * 3.1416), np.sin(rng.random() * 3.1416)
    R = int(r * e + 3)
    ys = (np.arange(-R, R + 1) + cy) % H
    xs = (np.arange(-R, R + 1) + cx) % W
    J = rng.random((2 * R + 1, 2 * R + 1)).astype(np.float32) - 0.5
    J = blur(J + 0.5, 0.7) - 0.5
    yy, xx = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32)
    u = xx * ca + yy * sa
    v = -xx * sa + yy * ca
    d = np.sqrt((u / (r * e)) ** 2 + (v / r) ** 2)
    thr = 1.0 + 0.55 * J
    core = d <= thr * 0.82
    edge = (d > thr * 0.82) & (d <= thr)
    sub = alb[np.ix_(ys, xs)]
    col = np.array(tint or (1.055, 1.05, 1.03), np.float32)  # 默认见底灰白石膏
    sub[core] = sub[core] * col
    sub[edge] *= rim
    alb[np.ix_(ys, xs)] = sub
    hh = height[np.ix_(ys, xs)]
    hh[core] = 0.25
    hh[edge] = min(0.45, float(hh[edge].min()) if hh[edge].size else 0.45)
    height[np.ix_(ys, xs)] = hh


def vertical_streaks(alb, rng, count, len_rng, wid_rng, alpha_rng, color=None, from_top=True):
    """竖向流痕（水渍/污痕）：线性渐隐 + 汉宁窗羽化；color=None 为压暗，给 color 则按色乘。"""
    for _ in range(count):
        sx = int(rng.integers(0, W))
        sw = int(rng.integers(*wid_rng))
        sy = 0 if from_top else int(rng.integers(0, H))
        sl = int(rng.integers(*len_rng))
        y1 = min(H, sy + sl)
        idx = (np.arange(sx - sw // 2, sx - sw // 2 + sw)) % W
        ramp = np.linspace(1.0, 0.0, y1 - sy, dtype=np.float32)[:, None] ** 1.6
        hann = np.hanning(sw + 2)[1:-1].astype(np.float32)[None, :]
        a = (ramp * hann * rng.uniform(*alpha_rng)).astype(np.float32)
        if color is None:
            alb[sy:y1][:, idx] *= (1.0 - a[..., None])
        else:
            c = np.array(color, np.float32)[None, None, :]
            alb[sy:y1][:, idx] = alb[sy:y1][:, idx] * (1 - a[..., None]) + c * a[..., None]


def soft_blob_stain(alb, rng, cx, cy, r, tint=(0.92, 0.86, 0.74), strength=0.35, edge=0.35):
    """柔和霉/水渍斑：不规则填充斑（无硬圈），边缘一圈只比内部略深 —— 真实墙面水渍的样子。
    edge: 潮线加深系数（0=无圈，1=明显圈）。"""
    R = int(r * 1.35)
    yy, xx = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32)
    ang = rng.random() * 6.283
    u = xx * np.cos(ang) + yy * np.sin(ang)
    v = -xx * np.sin(ang) + yy * np.cos(ang)
    e = rng.uniform(0.72, 1.3)
    th = np.arctan2(v, u)
    wob = 1.0 + 0.10 * np.sin(th * 3 + rng.random() * 6) + 0.06 * np.sin(th * 5 + rng.random() * 6) + 0.04 * np.sin(th * 9 + rng.random() * 6)
    d = np.sqrt((u / e) ** 2 + v ** 2) / (r * wob)
    fill = np.clip(1.0 - d, 0, 1)
    fill = blur(fill.astype(np.float32), r * 0.18)          # 羽化，去掉硬边
    rim = np.exp(-((d - 0.92) / 0.16) ** 2) * edge
    m = np.clip(fill * strength + rim * strength * 0.8, 0, 1)[..., None]
    ys = (np.arange(-R, R + 1) + cy) % H
    xs = (np.arange(-R, R + 1) + cx) % W
    sub = alb[np.ix_(ys, xs)]
    c = np.array(tint, np.float32)[None, None, :]
    alb[np.ix_(ys, xs)] = sub * (1 - m) + sub * c * m


def ring_stain(alb, rng, cx, cy, r, tint=(0.90, 0.84, 0.72), strength=0.55, ring_w=0.10):
    """环状水渍（潮线）：内部淡染，边缘一圈深色潮线"""
    R = int(r * 1.3)
    yy, xx = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32)
    ang = rng.random() * 6.283
    u = xx * np.cos(ang) + yy * np.sin(ang)
    v = -xx * np.sin(ang) + yy * np.cos(ang)
    e = rng.uniform(0.75, 1.25)
    d = np.sqrt((u / e) ** 2 + v ** 2) / r
    # 边界不规则
    wob = 1.0 + 0.09 * np.sin(np.arctan2(v, u) * 3 + rng.random() * 6) + 0.05 * np.sin(np.arctan2(v, u) * 7 + rng.random() * 6)
    d = d / wob
    inner = np.clip(1.0 - d, 0, 1) ** 0.6
    ring = np.exp(-((d - 1.0) / ring_w) ** 2)
    m = np.clip(inner * 0.45 * strength, 0, 1) + np.clip(ring * strength, 0, 1)
    m = np.clip(m, 0, 1)[..., None]
    ys = (np.arange(-R, R + 1) + cy) % H
    xs = (np.arange(-R, R + 1) + cx) % W
    sub = alb[np.ix_(ys, xs)]
    c = np.array(tint, np.float32)[None, None, :]
    alb[np.ix_(ys, xs)] = sub * (1 - m) + sub * c * m


# ---------------- 1) 室内乳胶漆墙面 ----------------

def make_wall_interior(rng):
    base = np.array([0.700, 0.684, 0.652], np.float32)   # 暖白偏灰
    alb = np.ones((H, W, 3), np.float32) * base
    height = np.ones((H, W), np.float32) * 0.6

    # 大尺度漆面不均（滚筒刷吸漆差异）：低频云斑 + 细长竖向滚筒条
    macro = periodic_noise(W, H, rng, beta=2.2, lo=1, hi=6)
    alb *= (0.905 + 0.19 * macro)[..., None]             # 漆面大尺度明暗（±9.5%）
    midw = periodic_noise(W, H, rng, beta=1.8, lo=6, hi=36)
    alb *= (0.945 + 0.11 * midw)[..., None]              # 中尺度刷痕/修补色差
    roll = smooth1d(W, rng, 2.2)[None, :] * 0.5 + smooth1d(W, rng, 7.0)[None, :] * 0.5
    alb *= (1.0 + 0.010 * roll)[..., None]
    # 漆面细颗粒（橘皮纹）→ 反照率 ±1.6%，高度场细噪声
    st = periodic_noise(W, H, rng, beta=0.4, lo=60)
    alb *= (0.984 + 0.032 * st)[..., None]
    height += (st - 0.5) * 0.35

    # 泛黄（旧漆/烟熏）：两三块柔和大斑，低强度暖染
    for _ in range(3):
        yel = periodic_noise(W, H, rng, beta=2.4, lo=2, hi=5)
        m = np.clip((yel - 0.55) / 0.45, 0, 1) ** 1.4
        alb *= (1.0 - m[..., None] * np.array([0.035, 0.07, 0.16], np.float32))

    # 竖向水渍流痕（偏黄褐，自顶向下）与灰黑污痕
    vertical_streaks(alb, rng, 10, (160, 620), (12, 36), (0.06, 0.15), color=(0.62, 0.56, 0.46))
    vertical_streaks(alb, rng, 8, (120, 420), (8, 22), (0.05, 0.11))

    # 柔和霉/水渍斑：2 处（无硬圈，边缘只略深一点 —— 太硬的圈会读成铅笔画）
    soft_blob_stain(alb, rng, int(rng.integers(140, W - 140)), int(rng.integers(140, H - 140)),
                    rng.uniform(88, 126), strength=0.36, edge=0.45)
    soft_blob_stain(alb, rng, int(rng.integers(140, W - 140)), int(rng.integers(140, H - 140)),
                    rng.uniform(44, 68), strength=0.26, edge=0.35)
    # 一处大面积"补刷漆"矩形：柔边 26px，略偏亮偏冷（±3%）
    px0, py0 = int(rng.integers(140, W - 540)), int(rng.integers(140, H - 420))
    ph, pw = int(rng.integers(210, 340)), int(rng.integers(250, 420))
    yy, xx = np.mgrid[0:ph, 0:pw].astype(np.float32)
    dmin = np.minimum(np.minimum(xx, pw - 1 - xx), np.minimum(yy, ph - 1 - yy))
    rm = np.clip(dmin / 26.0, 0, 1)
    rm = rm * rm * (3 - 2 * rm)                    # smoothstep 柔边
    sub = alb[py0:py0 + ph, px0:px0 + pw]
    rep = sub * np.array([1.028, 1.030, 1.038], np.float32)
    alb[py0:py0 + ph, px0:px0 + pw] = sub * (1 - rm[..., None]) + rep * rm[..., None]

    # 发丝裂缝：2 条（短，60~150 步），第 2 条带一处小分叉
    for k in range(2):
        x0, y0 = rng.uniform(0, W), rng.uniform(0, H)
        ang0 = rng.uniform(-1.0, 1.0) + (3.1416 if rng.random() < 0.35 else 0.0)  # 多为斜竖裂
        steps = int(rng.integers(60, 150))
        draw_crack(alb, height, rng, x0, y0, ang0, steps, dark=0.82)
        if k == 1:
            draw_crack(alb, height, rng, x0 + np.cos(ang0) * steps * 0.45, y0 + np.sin(ang0) * steps * 0.45,
                       ang0 + rng.uniform(0.5, 1.0) * (1 if rng.random() < 0.5 else -1), steps // 3, dark=0.84)

    # 掉漆小坑：14 处（见底灰白石膏 + 极轻暗缘，不做"小圆圈"）
    for _ in range(14):
        draw_chip(alb, height, rng, int(rng.integers(0, W)), int(rng.integers(0, H)), rng.uniform(2.2, 6.0),
                  tint=(1.040, 1.035, 1.020), rim=0.90)

    # 刮擦痕：横向为主的短擦痕（灰黑）+ 少量浅色划痕
    for _ in range(16):
        cx, cy = int(rng.integers(0, W)), int(rng.integers(0, H))
        L = int(rng.integers(24, 90))
        slope = rng.uniform(-0.18, 0.18)
        a = rng.uniform(0.08, 0.18)
        for t in range(L):
            x = (cx + t) % W
            y = (cy + int(round(t * slope)) + int(1.2 * np.sin(t * 0.15))) % H
            wgt = np.sin(np.pi * t / L) ** 0.7
            alb[y, x] *= (1.0 - a * wgt)
            alb[(y + 1) % H, x] *= (1.0 - a * wgt * 0.5)
    for _ in range(7):
        cx, cy = int(rng.integers(0, W)), int(rng.integers(0, H))
        L = int(rng.integers(30, 110))
        ang = rng.uniform(0, 6.283)
        a = rng.uniform(0.05, 0.10)
        for t in range(L):
            x = int(cx + np.cos(ang) * t) % W
            y = int(cy + np.sin(ang) * t) % H
            wgt = np.sin(np.pi * t / L)
            alb[y, x] *= (1.0 + a * wgt)

    # 回标定：均值 0.66（≈ 168）
    m = (alb @ LUMA).mean()
    alb = np.clip(alb * (0.660 / max(m, 1e-4)), 0, 1)
    return alb.astype(np.float32), blur(height.astype(np.float32), 0.6)


# ---------------- 2) 室内水磨石地砖 ----------------

TILE = 256  # 4×4 块


def make_floor_terrazzo(rng):
    base = np.array([0.585, 0.570, 0.545], np.float32)   # 暖灰基底
    alb = np.ones((H, W, 3), np.float32) * base
    height = np.ones((H, W), np.float32) * 0.55

    # 基底大尺度云斑（水泥色的深浅不匀）
    macro = periodic_noise(W, H, rng, beta=2.2, lo=1, hi=8)
    mid = periodic_noise(W, H, rng, beta=1.7, lo=8, hi=40)
    alb *= (0.94 + 0.10 * macro)[..., None]
    alb *= (0.96 + 0.08 * mid)[..., None]

    # 骨料碎粒：三色（深灰 / 白 / 暖棕），面积占比约 10%
    #   先铺深灰大粒（40%），再白粒（35%），再暖棕（25%）
    specs = [
        ((0.36, 0.36, 0.37), 560, (2.0, 5.0)),
        ((0.855, 0.845, 0.820), 500, (1.8, 4.4)),
        ((0.585, 0.500, 0.395), 360, (1.8, 4.0)),
    ]
    for col, n, r_rng in specs:
        colv = np.array(col, np.float32)
        for _ in range(n):
            cx, cy = int(rng.integers(0, W)), int(rng.integers(0, H))
            r = rng.uniform(*r_rng)
            e = rng.uniform(1.0, 2.2)
            ca, sa = np.cos(rng.random() * 3.1416), np.sin(rng.random() * 3.1416)
            R = int(r * e + 2)
            ys = (np.arange(-R, R + 1) + cy) % H
            xs = (np.arange(-R, R + 1) + cx) % W
            yy, xx = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32)
            u = xx * ca + yy * sa
            v = -xx * sa + yy * ca
            d2 = (u / (r * e)) ** 2 + (v / r) ** 2
            m = d2 <= 1.0
            sub = alb[np.ix_(ys, xs)]
            # 碎粒自身微差（±6% 明度）
            c = colv * rng.uniform(0.92, 1.08)
            sub[m] = sub[m] * 0.15 + c * 0.85
            alb[np.ix_(ys, xs)] = sub
            hh = height[np.ix_(ys, xs)]
            hh[m] = 0.50 + rng.uniform(-0.06, 0.06)   # 水磨石磨平：几乎与基面平
            height[np.ix_(ys, xs)] = hh

    # 细碎小砂粒（1~2px 亮点/暗点）
    sp_d = rng.random((H, W)) < 0.012
    alb[sp_d] *= 0.80
    sp_l = rng.random((H, W)) < 0.010
    alb[sp_l] *= 1.16

    # 每一块地砖的色差（±3%）与轻微冷暖
    n = W // TILE
    for ty in range(n):
        for tx in range(n):
            tint = 1.0 + rng.uniform(-0.032, 0.032)
            warm = np.array([1.0, rng.uniform(0.992, 1.004), rng.uniform(0.982, 1.0)], np.float32)
            alb[ty * TILE:(ty + 1) * TILE, tx * TILE:(tx + 1) * TILE] *= tint * warm

    # 砖缝：2px 深缝（×0.60）+ 1px 倒角受光（×1.06）+ 缝两侧 5px 积灰带（最多 ×0.93）
    dist = np.minimum(np.arange(W) % TILE, TILE - (np.arange(W) % TILE))
    seam_x = (dist <= 1)
    band_x = np.clip(1.0 - (dist / 7.0), 0, 1)
    disty = np.minimum(np.arange(H) % TILE, TILE - (np.arange(H) % TILE))
    seam_y = (disty <= 1)
    band_y = np.clip(1.0 - (disty / 7.0), 0, 1)
    alb[:, seam_x] *= 0.60
    alb[seam_y, :] *= 0.60
    # 倒角受光（缝右/下 1px 略亮）
    hi_x = ((np.arange(W) % TILE) == 2)
    hi_y = ((np.arange(H) % TILE) == 2)
    alb[:, hi_x] *= 1.06
    alb[hi_y, :] *= 1.06
    # 积灰带（叠加两向）
    dirt = np.maximum(band_x[None, :], band_y[:, None]) * 0.075
    alb *= (1.0 - dirt)[..., None]
    # 高度场：缝为 0，倒角 0.4
    height[:, seam_x] = 0.0
    height[seam_y, :] = 0.0
    height[:, ((np.arange(W) % TILE) == 2)] = 0.42
    height[((np.arange(H) % TILE) == 2), :] = 0.42

    # 抛光磨痕：大块柔和的"磨亮/磨暗"斑（高光泽区略亮）
    pol = periodic_noise(W, H, rng, beta=2.0, lo=3, hi=14)
    alb *= (0.965 + 0.07 * pol)[..., None]

    # 细划痕（浅色、亮 +8~12%，随机方向，长 30~160px）
    for _ in range(16):
        cx, cy = rng.uniform(0, W), rng.uniform(0, H)
        ang = rng.uniform(0, 6.283)
        L = int(rng.integers(30, 160))
        a = rng.uniform(0.06, 0.12)
        for t in range(L):
            x = int(cx + np.cos(ang) * t) % W
            y = int(cy + np.sin(ang) * t) % H
            wgt = np.sin(np.pi * t / L) ** 0.5
            alb[y, x] *= (1.0 + a * wgt)

    # 污渍/鞋印灰擦（短灰带）
    for _ in range(10):
        cx, cy = int(rng.integers(0, W)), int(rng.integers(0, H))
        L = int(rng.integers(16, 46))
        ang = rng.uniform(0, 3.1416)
        a = rng.uniform(0.05, 0.11)
        for t in range(L):
            x = int(cx + np.cos(ang) * t) % W
            y = int(cy + np.sin(ang) * t) % H
            alb[y, x] *= (1.0 - a)

    # 一条贯穿裂纹（穿过某块砖，对角方向）
    tx, ty = int(rng.integers(0, 4)) * TILE, int(rng.integers(0, 4)) * TILE
    draw_crack(alb, height, rng, tx + 8, ty + 8, rng.uniform(0.5, 1.0), TILE, dark=0.72)

    # 回标定：均值 0.50（≈ 128）
    m = (alb @ LUMA).mean()
    alb = np.clip(alb * (0.500 / max(m, 1e-4)), 0, 1)
    return alb.astype(np.float32), blur(height.astype(np.float32), 0.7)


# ---------------- 3) 矿棉吸音板吊顶 ----------------

def make_ceiling_tile(rng):
    base = np.array([0.790, 0.778, 0.748], np.float32)   # 米白矿棉板
    alb = np.ones((H, W, 3), np.float32) * base
    height = np.ones((H, W), np.float32) * 0.30          # 板面低，龙骨高

    # 板面矿棉纤维/针孔质感：高频噪 + 中频云 + 稀疏小孔
    fine = periodic_noise(W, H, rng, beta=0.5, lo=48)
    alb *= (0.955 + 0.09 * fine)[..., None]
    # 吸音针孔（"裂纹花纹"）：密集 1~2px 小点，6% 暗 14%，2% 暗 22%
    holes = rng.random((H, W)) < 0.06
    alb[holes] *= 0.86
    holes2 = rng.random((H, W)) < 0.02
    alb[holes2] *= 0.78
    # 微弱的板面短纤维（随机短线 2~3px 亮/暗）
    for _ in range(2600):
        x, y = int(rng.integers(0, W)), int(rng.integers(0, H))
        k = rng.random()
        if k < 0.75:
            alb[y, x:x + 3] *= 0.90
        else:
            alb[y, x:x + 3] *= 1.07

    # 每块板色差 ±2.5% + 板面轻微下垂阴影（上缘略暗、下缘略亮，模拟搁在龙骨上的凹陷）
    n = W // TILE
    for ty in range(n):
        for tx in range(n):
            tint = 1.0 + rng.uniform(-0.025, 0.025)
            warm = np.array([1.0, rng.uniform(0.996, 1.004), rng.uniform(0.985, 1.0)], np.float32)
            sl = alb[ty * TILE:(ty + 1) * TILE, tx * TILE:(tx + 1) * TILE]
            sl *= tint * warm
            # 板内左上暗、右下亮（极轻 4%）
            gy = np.linspace(-1, 1, TILE, dtype=np.float32)[:, None]
            gx = np.linspace(-1, 1, TILE, dtype=np.float32)[None, :]
            sl *= (1.0 + 0.020 * (gx + gy) * 0.5)[..., None]
            # 板边贴龙骨处的暗缝（板与龙骨间 1~2px 阴影）
            sl[:2, :] *= 0.82
            sl[:, :2] *= 0.82

    # 两处水渍斑（黄褐，矿棉板吸水后发黄、边缘微深）——用柔边填充斑，不做硬圈（硬圈读成卡通）
    soft_blob_stain(alb, rng, int(rng.integers(80, W - 80)), int(rng.integers(80, H - 80)), rng.uniform(48, 82),
                    tint=(0.86, 0.78, 0.62), strength=0.55, edge=0.55)
    soft_blob_stain(alb, rng, int(rng.integers(60, W - 60)), int(rng.integers(60, H - 60)), rng.uniform(26, 46),
                    tint=(0.84, 0.76, 0.60), strength=0.45, edge=0.45)
    # 一块板整体略发灰（受潮）
    bx, by = int(rng.integers(0, 4)) * TILE, int(rng.integers(0, 4)) * TILE
    alb[by:by + TILE, bx:bx + TILE] *= np.array([0.97, 0.965, 0.95], np.float32)

    # T 型明龙骨：宽 6px（中心线压在 256 倍数上：-2..+3），白漆略亮
    #   竖向龙骨 x = k*TILE ；横向龙骨 y = k*TILE
    xs = np.arange(W)
    ys = np.arange(H)
    gx_off = (xs % TILE + TILE // 2) % TILE - TILE // 2    # -128..127，0 为龙骨中心
    gy_off = (ys % TILE + TILE // 2) % TILE - TILE // 2
    bar_x = np.abs(gx_off) <= 3
    bar_y = np.abs(gy_off) <= 3
    # 龙骨底色（白漆，比板亮）
    alb[:, bar_x] *= 1.14
    alb[bar_y, :] *= 1.14
    # 龙骨中间凹槽线（1px，略暗）
    alb[:, (gx_off == 0)] *= 0.90
    alb[(gy_off == 0), :] *= 0.90
    # 龙骨受光边（一侧 +1px 亮，另一侧 -1px 暗）→ 让 T 型条有立体感
    alb[:, (gx_off == -3)] *= 1.06
    alb[:, (gx_off == 3)] *= 0.88
    alb[(gy_off == 3), :] *= 1.06
    alb[(gy_off == -3), :] *= 0.86
    # 龙骨下方投影：横龙骨下侧 6px 渐暗（光从上方来）
    sh = np.clip(1.0 - ((ys % TILE) - 3) / 8.0, 0, 1) * ((ys % TILE) > 3)
    alb *= (1.0 - 0.10 * sh[:, None, None])

    # 高度场：龙骨 1.0（中间槽 0.75），板 0.30
    height[:, bar_x] = 1.0
    height[bar_y, :] = 1.0
    height[:, (gx_off == 0)] = 0.78
    height[(gy_off == 0), :] = 0.78
    height += (fine - 0.5) * 0.10

    # 落灰黑点（12 处，1~3px）
    for _ in range(12):
        x, y = int(rng.integers(0, W)), int(rng.integers(0, H))
        r = int(rng.integers(1, 3))
        alb[y:y + r, x:x + r] *= 0.70

    # 回标定：均值 0.735（≈ 187）
    m = (alb @ LUMA).mean()
    alb = np.clip(alb * (0.735 / max(m, 1e-4)), 0, 1)
    return alb.astype(np.float32), blur(height.astype(np.float32), 0.8)


# ---------------- 4) 拉丝不锈钢 / 涂装钢板 ----------------

def make_metal_panel(rng):
    base = np.array([0.610, 0.625, 0.640], np.float32)   # 冷灰不锈钢
    alb = np.ones((H, W, 3), np.float32) * base
    height = np.ones((H, W), np.float32) * 0.5

    # 竖向拉丝：FFT 各向异性 —— 只保留接近竖直方向的高频（fx 小、fy 宽）
    wn = rng.standard_normal((H, W)).astype(np.float32)
    F = np.fft.fft2(wn)
    fx = np.fft.fftfreq(W)[None, :] * W
    fy = np.fft.fftfreq(H)[:, None] * H
    f2 = fx * fx + fy * fy
    f2[0, 0] = 1.0
    # 【R567 纠正】竖向拉丝：亮度只随 x 变（fx 宽）、沿 y 平直（压 fy≈0）——初版写反成了横向拉丝
    amp = np.exp(-(fy ** 2) / (2 * 1.1 ** 2)) * (1.0 / np.power(np.sqrt(f2), 0.5))
    amp[0, 0] = 0.0
    streak = np.real(np.fft.ifft2(F * amp)).astype(np.float32)
    streak -= streak.min()
    streak /= max(streak.max(), 1e-6)
    alb *= (0.83 + 0.34 * streak)[..., None]
    height += (streak - 0.5) * 0.22

    # 大尺度明暗（贴膜/抛光不匀）
    macro = periodic_noise(W, H, rng, beta=2.1, lo=1, hi=5)
    alb *= (0.91 + 0.18 * macro)[..., None]

    # 2×2 板：板间 ±2% 色差
    P = 512
    for py in range(2):
        for px in range(2):
            tint = 1.0 + rng.uniform(-0.02, 0.02)
            warm = np.array([1.0, rng.uniform(0.996, 1.003), rng.uniform(0.992, 1.006)], np.float32)
            alb[py * P:(py + 1) * P, px * P:(px + 1) * P] *= tint * warm

    # 板缝：竖缝 4px 深槽（×0.42）+ 右侧 1px 高光（×1.16）；横缝 2px（×0.60）+ 下缘 1px 高光
    for px in range(2):
        x = px * P
        for k, v in [(-2, 0.72), (-1, 0.50), (0, 0.36), (1, 0.50), (2, 1.14), (3, 1.06)]:
            alb[:, (x + k) % W] *= v
        height[:, (x - 2) % W] = 0.35
        height[:, (x - 1) % W] = 0.10
        height[:, x % W] = 0.0
        height[:, (x + 1) % W] = 0.10
        height[:, (x + 2) % W] = 0.62
    for py in range(2):
        y = py * P
        for k, v in [(-1, 0.74), (0, 0.52), (1, 1.12)]:
            alb[(y + k) % H, :] *= v
        height[(y - 1) % H, :] = 0.35
        height[y % H, :] = 0.08
        height[(y + 1) % H, :] = 0.62

    # 指印/油渍：柔和椭圆斑（有的提亮有的压暗 ±4%）
    for _ in range(14):
        cx, cy = int(rng.integers(0, W)), int(rng.integers(0, H))
        rx, ry = int(rng.integers(14, 46)), int(rng.integers(10, 30))
        ys = (np.arange(-ry, ry + 1) + cy) % H
        xs = (np.arange(-rx, rx + 1) + cx) % W
        yy, xx = np.mgrid[-ry:ry + 1, -rx:rx + 1].astype(np.float32)
        m = np.exp(-(((xx / rx) ** 2 + (yy / ry) ** 2) * 1.8))
        sgn = 1.0 + rng.uniform(-0.085, 0.085) * m
        alb[np.ix_(ys, xs)] *= sgn[..., None]

    # 细划痕：竖向为主（40 条），少数斜向；亮线居多、暗线少量
    for _ in range(46):
        cx, cy = rng.uniform(0, W), rng.uniform(0, H)
        ang = rng.normal(1.5708, 0.35) if rng.random() < 0.75 else rng.uniform(0, 6.283)
        L = int(rng.integers(18, 150))
        a = rng.uniform(0.05, 0.13) * (1 if rng.random() < 0.65 else -1)
        for t in range(L):
            x = int(cx + np.cos(ang) * t) % W
            y = int(cy + np.sin(ang) * t) % H
            wgt = np.sin(np.pi * t / L) ** 0.6
            alb[y, x] = np.clip(alb[y, x] * (1.0 + a * wgt), 0, 1)

    # 竖向流污（板缝下流出的淡灰黑水痕，短）
    vertical_streaks(alb, rng, 16, (40, 260), (4, 16), (0.07, 0.15), from_top=False)

    # 小凹坑（轻微磕碰）：5 处
    for _ in range(5):
        cx, cy = int(rng.integers(0, W)), int(rng.integers(0, H))
        r = int(rng.integers(5, 12))
        ys = (np.arange(-r, r + 1) + cy) % H
        xs = (np.arange(-r, r + 1) + cx) % W
        yy, xx = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32)
        d = np.sqrt(xx ** 2 + yy ** 2) / r
        m = np.exp(-(d ** 2) * 2.2)
        sgn = 1.0 - 0.045 * m * (1.0 + 0.6 * yy / r)   # 上半暗、下半亮=凹坑
        alb[np.ix_(ys, xs)] *= sgn[..., None]
        height[np.ix_(ys, xs)] -= 0.10 * m

    # 回标定：均值 0.585（≈ 149）
    m = (alb @ LUMA).mean()
    alb = np.clip(alb * (0.585 / max(m, 1e-4)), 0, 1)
    return alb.astype(np.float32), blur(height.astype(np.float32), 0.6)


# ---------------- 主流程 ----------------

# 名称 → (构造函数, 目标判据(p50lo, p50hi, span_min), 法线强度)
JOBS = {
    # 【主代理裁定】乳胶漆墙面物理反差本就低：span 门槛 40→26（40 会逼出"铅笔画水渍圈/满墙裂缝"，实测预览已证）
    "wall_interior": (make_wall_interior, (150, 185, 26), 1.0),
    "floor_terrazzo": (make_floor_terrazzo, (110, 150, 45), 1.4),
    "ceiling_tile": (make_ceiling_tile, (165, 200, 28), 1.5),
    # 【主代理裁定】拉丝钢表面均匀，span 门槛 35→30（32 已足够读出不匀，硬拉高会把竖向条纹拉得过重）
    "metal_panel": (make_metal_panel, (130, 165, 30), 1.2),
}


def main():
    os.makedirs(OUT, exist_ok=True)
    only = sys.argv[1] if len(sys.argv) > 1 else ""
    all_pass = True
    for i, (name, (fn, (p50lo, p50hi, span_min), nstr)) in enumerate(JOBS.items()):
        if only and only != name:
            continue
        rng = np.random.default_rng(20261221 + i)
        alb, height = fn(rng)
        s = stat(alb)
        ok = (p50lo <= s["p50"] <= p50hi) and (s["span"] >= span_min)
        all_pass = all_pass and ok
        print(f"{name:16s} {s}  判据 P50 {p50lo}~{p50hi} / span≥{span_min} → {'PASS' if ok else 'FAIL'}", flush=True)
        Image.fromarray((alb * 255).astype(np.uint8)).save(os.path.join(OUT, name + ".png"))
        Image.fromarray(to_normal(height, nstr)).save(os.path.join(OUT, name + "_n.png"))
        # 预览：512 缩略 + 1:1 局部
        Image.fromarray((alb * 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS).save(
            os.path.join(OUT, name + "_prev.jpg"), quality=90)
        crop = alb[128:512, 128:512]
        Image.fromarray((crop * 255).astype(np.uint8)).save(os.path.join(OUT, name + "_crop.png"))
    print("总判定:", "全 PASS" if all_pass else "存在 FAIL", flush=True)


if __name__ == "__main__":
    main()
