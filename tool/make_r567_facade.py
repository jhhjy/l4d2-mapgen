# -*- coding: utf-8 -*-
"""
R567 外立面混凝土生成器（主代理亲自版）—— 当前 v4（2026-12-18 深夜，R567 实拍后返工）
—— 演进：v1 波点墙纸 → v2 细缝弱对比 → v3 加宽缝 (±4% 板差) → v4 强对比。
v4 的实拍依据（22:06/22:11 两轮 9 站验证帧）：v3 在 4.06 texel/u 下投屏并叠 vrad 光照后，
板缝完全看不见、板间色差看不出，整面墙读成"米灰光板 + 稀疏圆点"（用户评：观感很一般）。
v4 对照实拍预制板立面（嵌缝胶槽 / 凹缝 + 崩边受光）重做：
  · 板缝近黑：竖缝 7px 梯度 (-3..+3) = 0.92/0.68/0.42/0.26/0.46/0.80/1.10，横缝 6px；凹槽高度 0 → 法线也出阴影线；
  · 板间色差 ±9% 明度 + 独立冷暖倾向（相邻板可辨）；
  · 螺栓孔 d≈8.4px、孔心 0.42→0.32 背光、下缘 1.10 受光；
  · 雨痕 120 道（0.09~0.20）、泛碱 30 道、板底积灰带 18% 高度 ×11%；
  · 其余保留：竖向水洗带 / 水平浇筑层线 / 气孔砂粒 / 发丝裂缝 / 修补块 / 周期低频。
产出：facade_concrete.png（albedo）+ facade_concrete_n.png（法线），1024×1024，sRGB / 切线空间。
判据（沿用 R565 外观门禁）：P50 140~165，P5–P95 跨度 ≥ 50。
"""
import os
import numpy as np
from PIL import Image, ImageFilter

W = H = 1024
PANEL = 256          # 单块板 256px（4×4 共 16 块）；FACADE_UV=4.06 下每块约 1.2m
OUT = r"D:\L4D2_Work\_r567_facade"
LUMA = np.array([0.299, 0.587, 0.114], np.float32)


# ---------- 基础工具 ----------

def periodic_noise(w, h, rng, beta=2.0, lo=1, hi=None):
    """周期随机场：白噪声 → FFT → 按 1/f^beta 衰减 → 逆变换。
    天然四方连续，贴图平铺不会出现"某侧突然变暗"的低频接缝。"""
    wn = rng.standard_normal((h, w)).astype(np.float32)
    F = np.fft.fft2(wn)
    fy = np.fft.fftfreq(h)[:, None] * h
    fx = np.fft.fftfreq(w)[None, :] * w
    f = np.sqrt(fx * fx + fy * fy)
    f[0, 0] = 1.0
    amp = 1.0 / np.power(f, beta)
    if hi is not None:
        amp = amp * (f <= hi)
    amp = amp * (f >= lo)
    amp[0, 0] = 0.0
    out = np.real(np.fft.ifft2(F * amp)).astype(np.float32)
    out -= out.min()
    out /= max(out.max(), 1e-6)
    return out


def blur(a, r):
    """numpy 数组高斯模糊（借 PIL）"""
    img = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    return np.asarray(img.filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255.0


def to_normal(height, strength=1.6):
    """高度场 → 切线空间法线（DirectX 风格 G 向下，适配 Source $bumpmap）"""
    gy, gx = np.gradient(height)
    nx = -gx * strength
    ny = gy * strength
    nz = np.ones_like(nx)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx, ny, nz = nx / ln, ny / ln, nz / ln
    rgb = np.stack([nx * 0.5 + 0.5, ny * 0.5 + 0.5, nz * 0.5 + 0.5], axis=-1)
    return (np.clip(rgb, 0, 1) * 255).astype(np.uint8)


def lum255(alb):
    return float((alb @ LUMA).mean() * 255)


def stat(alb):
    l = alb @ LUMA
    q = np.percentile(l, [5, 50, 95])
    return dict(mean=round(float(l.mean() * 255), 1), p5=round(float(q[0] * 255), 1),
                p50=round(float(q[1] * 255), 1), p95=round(float(q[2] * 255), 1),
                span=round(float((q[2] - q[0]) * 255), 1))


# ---------- 主构造：清水混凝土外立面 ----------

def make_facade(rng):
    n = W // PANEL
    base = np.array([0.600, 0.594, 0.578], np.float32)        # 暖灰，中位明度约 150
    alb = np.ones((H, W, 3), np.float32) * base
    height = np.ones((H, W), np.float32)

    # 1) 大尺度明暗：以"竖向水洗带"为主（雨沿墙面向下冲出来的明暗条带）+ 少量云状斑驳。
    #    竖向条带比块状云斑更像真墙；用 FFT 只保留 fy≤2 的竖向低频，天然四方连续。
    wn = rng.standard_normal((H, W)).astype(np.float32)
    F = np.fft.fft2(wn)
    fy = np.fft.fftfreq(H)[:, None] * H
    fx = np.fft.fftfreq(W)[None, :] * W
    f = np.sqrt(fx * fx + fy * fy); f[0, 0] = 1.0
    amp = (1.0 / np.power(f, 1.6)) * (np.abs(fy) <= 2.0) * (f >= 1)
    amp[0, 0] = 0.0
    band = np.real(np.fft.ifft2(F * amp)).astype(np.float32)
    band -= band.min(); band /= max(band.max(), 1e-6)
    macro = periodic_noise(W, H, rng, beta=2.3, lo=1, hi=9)
    mid = periodic_noise(W, H, rng, beta=1.9, lo=8, hi=40)
    alb *= (0.765 + 0.47 * band)[..., None]     # 竖向水洗带：整条明/暗（周期）
    alb *= (0.93 + 0.14 * macro)[..., None]     # 大尺度块状（弱化，避免"云斑墙纸"）
    alb *= (0.93 + 0.14 * mid)[..., None]       # 中尺度：抹面不均

    # 2) 板间色差【v4 加强】：±9% 明度 + 独立冷暖倾向（每块板独立）。
    #    R567 实拍教训：v3 的 ±4% 在 vrad 光照压缩后几乎看不出分块，整面墙读成一张"灰纸"。
    #    参考实拍预制板立面（Dreamstime precast 近景 / VUB prefab gevelpanelen）：相邻板肉眼可辨深浅。
    for py in range(n):
        for px in range(n):
            tint = 1.0 + rng.uniform(-0.090, 0.090)
            wu = rng.uniform(-1.0, 1.0)               # 暖/冷倾向（-1 偏冷，+1 偏暖）
            warm = np.array([1.0 + 0.020 * wu, 1.0, 1.0 - 0.022 * wu], np.float32)
            alb[py * PANEL:(py + 1) * PANEL, px * PANEL:(px + 1) * PANEL] *= tint * warm

    # 3) 细微颗粒：骨料/水化不均（周期场高频层，线性叠加 ±3%）
    fine = periodic_noise(W, H, rng, beta=0.9, lo=40)
    alb *= (0.97 + 0.06 * fine)[..., None]

    # 4) 板缝【v4 强对比】：
    #    R567 实拍教训：v3 的 5px 缝（0.58~0.90）在 4.06 texel/u 投到屏幕并叠 vrad 光照后完全看不见，
    #    远看只剩"散点"。参考实拍预制板缝（嵌缝胶槽/凹缝）：是一道近乎纯黑的清晰暗线 + 一侧受光崩边。
    #    → 竖缝：(-3,0.95) (-2,0.68) (-1,0.42) (0,0.26) (1,0.46) (2,0.78) (3,1.10)；
    #      横缝：(-2,0.70) (-1,0.44) (0,0.26) (1,0.48) (2,0.82) (3,1.10)；右侧/下侧 1px 受光边。
    for px in range(n):
        x = px * PANEL
        for k, v in [(-3, 0.92), (-2, 0.68), (-1, 0.42), (0, 0.26), (1, 0.46), (2, 0.80), (3, 1.10)]:
            alb[:, (x + k) % W] *= v
        height[:, (x - 2) % W] = 0.55
        height[:, (x - 1) % W] = 0.25
        height[:, x % W] = 0.0
        height[:, (x + 1) % W] = 0.25
        height[:, (x + 2) % W] = 0.60
        height[:, (x + 3) % W] = 0.90
    for py in range(n):
        y = py * PANEL
        for k, v in [(-2, 0.70), (-1, 0.44), (0, 0.26), (1, 0.48), (2, 0.82), (3, 1.10)]:
            alb[(y + k) % H, :] *= v
        height[(y - 2) % H, :] = 0.55
        height[(y - 1) % H, :] = 0.25
        height[y % H, :] = 0.0
        height[(y + 1) % H, :] = 0.25
        height[(y + 2) % H, :] = 0.62
        height[(y + 3) % H, :] = 0.90

    # 5) 对拉螺栓孔【v4】：d≈8.4px（≈3.3cm），孔内压到 0.36~0.48（深凹背光），
    #   孔下缘一线受光 1.10、上缘 0.84；比 v3 略大略深，远看是一组有节奏的"锚点"而不是浮在表面的圆点。
    for py in range(n):
        for px in range(n):
            for fy in (0.28, 0.72):
                for fx in (0.28, 0.72):
                    cy = int(py * PANEL + fy * PANEL)
                    cx = int(px * PANEL + fx * PANEL)
                    r = 4.2
                    yy, xx = np.mgrid[-9:10, -9:10]
                    d = np.sqrt(xx ** 2 + yy ** 2)
                    ys0, xs0 = cy - 9, cx - 9
                    hole = d <= r
                    ring = (d > r) & (d <= r + 1.8)
                    # 孔内：中心最暗（背光锥形），孔下缘略亮，上缘略暗
                    shade = 0.42 - 0.10 * (yy / 9.0) - 0.08 * np.clip(1 - d / r, 0, 1)
                    sub = alb[ys0:ys0 + 19, xs0:xs0 + 19]
                    sub[hole] *= shade[hole][:, None]
                    ringv = np.where(yy > 0, 1.10, 0.84)
                    sub[ring] *= ringv[ring][:, None]
                    hh = height[ys0:ys0 + 19, xs0:xs0 + 19]
                    hh[hole] = 0.0
                    hh[ring] = 0.45

    # 6) 水平浇筑层线：每块板 2 道（1/3、2/3 高处），随周期正弦轻微起伏 1px，只压 2.5%
    for py in range(n):
        for f in (1 / 3, 2 / 3):
            y0 = py * PANEL + int(f * PANEL)
            for x in range(W):
                yy = (y0 + int(round(1.2 * np.sin(2 * np.pi * x / 256.0)))) % H
                alb[yy, x] *= 0.972
                height[yy, x] = min(height[yy, x], 0.82)

    # 7) 竖向雨痕【v4 加量加深】：自横缝缝口起、向下渐隐，0.09~0.20，宽度 6~30px 羽化（共 120 道）
    for _ in range(120):
        sx = int(rng.integers(0, W))
        sw = int(rng.integers(6, 30))
        sy = int(rng.integers(0, n)) * PANEL + 2
        sl = int(rng.integers(70, 480))
        y1 = min(H, sy + sl)
        x0, x1 = sx - sw // 2, sx + sw // 2
        idx = np.arange(x0, x0 + sw) % W
        ramp = np.linspace(1.0, 0.0, y1 - sy)[:, None] ** 1.5
        hann = np.hanning(sw)[None, :]
        a = (ramp * hann * rng.uniform(0.09, 0.20)).astype(np.float32)
        alb[sy:y1, idx] *= (1.0 - a[..., None])

    # 8) 泛碱白痕：少数缝口向下流出的浅色水垢（0.06~0.11 提亮），比雨痕更短更窄（共 30 道）
    for _ in range(30):
        sx = int(rng.integers(0, W))
        sw = int(rng.integers(4, 12))
        sy = int(rng.integers(0, n)) * PANEL + 1
        sl = int(rng.integers(30, 160))
        y1 = min(H, sy + sl)
        idx = np.arange(sx - sw // 2, sx - sw // 2 + sw) % W
        ramp = np.linspace(1.0, 0.0, y1 - sy)[:, None] ** 2.0
        hann = np.hanning(sw)[None, :]
        a = (ramp * hann * rng.uniform(0.06, 0.11)).astype(np.float32)
        alb[sy:y1, idx] *= (1.0 + a[..., None])

    # 8b) 窄流挂线【v5 新增】：真实预制板最抢眼的细节是缝口/孔下"细而深"的水线（2~5px 宽、30~220px 长），
    #     比宽羽化雨痕更锐利，mip 之后仍能留一条深色竖线；共 110 道（60% 自横缝口，40% 自某颗螺栓孔下缘）
    for i in range(110):
        if rng.random() < 0.60:
            sx = int(rng.integers(4, W - 4))
            sy = int(rng.integers(0, n)) * PANEL + 3
        else:
            px_ = int(rng.integers(0, n)); py_ = int(rng.integers(0, n))
            fx_ = (0.28, 0.72)[int(rng.integers(0, 2))]
            fy_ = (0.28, 0.72)[int(rng.integers(0, 2))]
            sx = int(px_ * PANEL + fx_ * PANEL) + int(rng.integers(-1, 2))
            sy = int(py_ * PANEL + fy_ * PANEL) + 6
        sw = int(rng.integers(2, 6))
        sl = int(rng.integers(30, 220))
        y1 = min(H, sy + sl)
        idx = np.arange(sx - sw // 2, sx - sw // 2 + sw) % W
        ramp = np.linspace(1.0, 0.0, y1 - sy)[:, None] ** 0.85
        hann = np.hanning(sw + 2)[1:-1][None, :] if sw > 1 else np.ones((1, 1), np.float32)
        a = (ramp * hann * rng.uniform(0.12, 0.28)).astype(np.float32)
        alb[sy:y1][:, idx] *= (1.0 - a[..., None])

    # 8c) 板顶流痕带【v5 新增】：每块板顶缘 16px 内向下渐隐压暗（水从横缝口漫出、先在缝下积污，最多 9%）
    for py in range(n):
        ys = py * PANEL + 3
        ye = ys + 16
        ramp = np.linspace(1.0, 0.0, ye - ys)[:, None, None] ** 1.4
        alb[ys:ye, :] *= (1.0 - 0.09 * ramp)

    # 8d) 高频骨料粒【v5 新增】：1~2px 颗粒（±3.5%），打破 v4 大尺度云斑的"喷枪柔光"感
    fine2 = periodic_noise(W, H, rng, beta=0.3, lo=110)
    alb *= (0.965 + 0.070 * fine2)[..., None]

    # 9) 板底积灰带【v4 加深】：每块板最下 18% 高度渐暗（最多 11%）
    for py in range(n):
        ys = py * PANEL + int(PANEL * 0.82)
        ye = min(H, (py + 1) * PANEL)
        ramp = np.linspace(0.0, 1.0, ye - ys)[:, None, None] ** 1.6
        alb[ys:ye, :] *= (1.0 - 0.11 * ramp)

    # 10) 气孔 / 砂粒：稀疏单像素，避免"喷砂涂料"感
    pore = rng.random((H, W)) < 0.006
    alb[pore] *= 0.80
    height[pore] -= 0.25
    agg = rng.random((H, W)) < 0.003
    alb[agg] *= 1.10

    # 11) 发丝裂缝：2 条，1px 宽随机游走，×0.80，不跨过孔（纯视觉）
    for _ in range(2):
        y = int(rng.integers(0, H))
        x = int(rng.integers(0, W))
        ang = rng.random() * 6.283
        for _ in range(int(rng.integers(140, 300))):
            ang += (rng.random() - 0.5) * 0.55
            y = int(y + np.sin(ang) * 1.2) % H
            x = int(x + np.cos(ang)) % W
            alb[y, x] *= 0.80
            height[y, x] = min(height[y, x], 0.75)

    # 12) 一处修补块：矩形，轻微偏亮偏冷，边缘柔和 —— 真实现浇墙常见
    py0, px0 = int(rng.integers(1, 3)) * PANEL + 40, int(rng.integers(1, 3)) * PANEL + 30
    ph, pw = 70, 110
    patch = alb[py0:py0 + ph, px0:px0 + pw]
    patch *= np.array([1.03, 1.035, 1.045], np.float32)
    # 边缘 3px 过渡（从 1.0 到 1.03）
    for k in range(3):
        f = 1.0 + 0.01 * (k + 1)
        alb[py0 + k, px0:px0 + pw] = alb[py0 + k, px0:px0 + pw] / 1.035 * f
        alb[py0 + ph - 1 - k, px0:px0 + pw] = alb[py0 + ph - 1 - k, px0:px0 + pw] / 1.035 * f

    # 13) 轻表面起伏：周期低频给高度场一点"手抹"感（法线不至于笔直得像贴纸）
    und = periodic_noise(W, H, rng, beta=2.0, lo=2, hi=24)
    height = height * 0.6 + und * 0.35

    # 14) 按目标中位回标定（150），防越改越暗
    m = (alb @ LUMA).mean()
    alb = np.clip(alb * (0.588 / max(m, 1e-4)), 0, 1)

    return alb.astype(np.float32), blur(height.astype(np.float32), 0.8)


def main():
    os.makedirs(OUT, exist_ok=True)
    rng = np.random.default_rng(20261219)
    alb, height = make_facade(rng)
    s = stat(alb)
    print("facade_v2 统计：", s, " 判据 P50 140~165 / 跨度≥50 →",
          "PASS" if (140 <= s["p50"] <= 165 and s["span"] >= 50) else "FAIL")
    Image.fromarray((alb * 255).astype(np.uint8)).save(os.path.join(OUT, "facade_concrete.png"))
    Image.fromarray(to_normal(height, 1.6)).save(os.path.join(OUT, "facade_concrete_n.png"))
    # 平铺自检：2×2 拼一张看有没有低频接缝（只用于目检）
    tile = np.tile(alb, (2, 2, 1))
    Image.fromarray((tile * 255).astype(np.uint8)).resize((1024, 1024), Image.LANCZOS).save(
        os.path.join(OUT, "facade_tile2x2.png"))
    print("写出 ->", OUT)


if __name__ == "__main__":
    main()





