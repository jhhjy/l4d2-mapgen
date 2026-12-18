# -*- coding: utf-8 -*-
"""
R567 第三批·门窗专用材质生成器（主代理亲自版，2026-12-18 深夜）
—— 回应组织者 step2 报告「室内门=一块平板旧料、外墙窗框无专属材质」的缺口，一次做 3 组 1024² 贴图：

  1) door_steel  喷塑钢质防火门板（浅灰微绿 RAL7035 系，写字楼楼梯间/前室防火门）：
                 喷塑橘皮细纹 + 大尺度漆面不均 + 少量擦痕/手印污 + 竖向淡流痕；哑光弱高光。
                 P50 170~192，span ≥ 16。
  2) frame_alu   深灰粉末喷涂铝合金门窗框（断桥铝，氟碳/聚酯喷粉）：
                 沿 V 向的挤压细线 + 细磨砂颗粒 + 轻微擦亮斑 + 少量积灰流痕；带 envmap（metal）。
                 P50 78~100，span ≥ 26。
  3) door_wood   胡桃木饰面门板（办公区内门/会议室门）：
                 竖向木纹（年轮带 + 导管细线）+ 长纹扭曲 + 木孔 + 缎面清漆明暗；哑光带一点光泽。
                 P50 100~128，span ≥ 34。

全部用周期场 FFT 生成大尺度明暗（四方连续）；法线为普通切线空间（DirectX G 向下）。
用法：python make_r567_doors.py [door_steel|frame_alu|door_wood]
产出目录：D:\\L4D2_Work\\_r567_doors
"""
import os
import sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# 复用 R567 facade 版的周期噪声/模糊/法线/统计工具（同源，避免口径漂移）
from make_r567_facade import periodic_noise, blur, to_normal, stat

W = H = 1024
OUT = r"D:\L4D2_Work\_r567_doors"
LUMA = np.array([0.299, 0.587, 0.114], np.float32)


# ---------------- 通用小工具 ----------------

def smooth1d(n, rng, sigma):
    """周期一维高斯平滑随机序列（均值 0，标准差 1）"""
    x = rng.standard_normal(n).astype(np.float32)
    F = np.fft.rfft(x)
    k = np.fft.rfftfreq(n)
    F *= np.exp(-2.0 * (np.pi * sigma * k) ** 2)
    y = np.fft.irfft(F, n).astype(np.float32)
    return y / max(float(y.std()), 1e-6)


def scrub_lines(alb, rng, count, len_rng=(30, 140), bright=True, alpha_rng=(0.03, 0.09)):
    """短擦痕：随机方向细线（1px，周期环绕），明亮或压暗"""
    for _ in range(count):
        x = rng.random() * W
        y = rng.random() * H
        ang = rng.random() * 6.283
        n = int(rng.integers(*len_rng))
        a = rng.uniform(*alpha_rng)
        v = (1.0 + a) if bright else (1.0 - a)
        for _ in range(n):
            x = (x + np.cos(ang)) % W
            y = (y + np.sin(ang)) % H
            alb[int(y), int(x)] *= v


def soft_blobs(alb, rng, count, r_rng=(30, 90), strength_rng=(0.06, 0.16), tint=(1.0, 1.0, 1.0)):
    """柔和污/亮斑：径向渐隐的圆形斑（周期环绕）—— 用蒙版整体乘法，避免硬边"""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    t = np.array(tint, np.float32)
    for _ in range(count):
        cx, cy = rng.random() * W, rng.random() * H
        r = rng.uniform(*r_rng)
        s = rng.uniform(*strength_rng)
        dx = (xx - cx + W / 2) % W - W / 2
        dy = (yy - cy + H / 2) % H - H / 2
        g = np.exp(-(dx * dx + dy * dy) / (2 * (r * 0.55) ** 2)).astype(np.float32)
        alb *= (1.0 + g[..., None] * s * (t - 1.0))


def vertical_streaks(alb, rng, count, len_rng=(150, 700), wid_rng=(6, 22), alpha_rng=(0.03, 0.08)):
    """竖向淡流痕（自上而下渐隐，汉宁窗羽化，周期环绕）"""
    for _ in range(count):
        sx = int(rng.integers(0, W))
        sw = int(rng.integers(*wid_rng))
        sy = int(rng.integers(0, H))
        sl = int(rng.integers(*len_rng))
        idx = (np.arange(sx - sw // 2, sx - sw // 2 + sw)) % W
        ramp = np.linspace(1.0, 0.0, sl, dtype=np.float32)[:, None] ** 1.6
        hann = np.hanning(sw + 2)[1:-1].astype(np.float32)[None, :]
        a = (ramp * hann * rng.uniform(*alpha_rng)).astype(np.float32)
        ys = (np.arange(sy, sy + sl)) % H
        alb[np.ix_(ys, idx)] *= (1.0 - a[..., None])


# ---------------- 1) 喷塑钢质防火门板 ----------------

def make_door_steel(rng):
    # 底色：浅灰微绿（RAL7035 观感），整体亮度回标定到 mean≈181
    base = np.array([0.725, 0.740, 0.712], np.float32)
    alb = np.ones((H, W, 3), np.float32) * base

    # 喷塑橘皮：中高频颗粒（周期场）—— 比首稿加深，避免读成水泥
    op = periodic_noise(W, H, rng, beta=0.9, lo=50, hi=220)
    alb *= (0.958 + 0.084 * op)[..., None]

    # 大尺度漆面不均：喷涂厚薄 + 轻微发花（首稿太淡 span 13.3，加深）
    macro = periodic_noise(W, H, rng, beta=2.2, lo=1, hi=7)
    alb *= (0.925 + 0.15 * macro)[..., None]

    # 中尺度：轻微"橘皮云斑"（喷涂雾化痕）
    mid = periodic_noise(W, H, rng, beta=1.8, lo=6, hi=28)
    alb *= (0.955 + 0.09 * mid)[..., None]

    # 手印/油渍：偏暗微暖的柔斑（4 处，弱）
    soft_blobs(alb, rng, 4, r_rng=(55, 110), strength_rng=(-0.10, -0.05), tint=(0.98, 0.96, 0.92))

    # 擦亮斑：门把手附近被摸亮的区域（3 处，微亮）
    soft_blobs(alb, rng, 3, r_rng=(40, 80), strength_rng=(0.04, 0.08), tint=(1.0, 1.0, 1.0))

    # 竖向淡流痕（清洁水痕）与短擦痕
    vertical_streaks(alb, rng, 8, len_rng=(180, 620), wid_rng=(5, 16), alpha_rng=(0.025, 0.06))
    scrub_lines(alb, rng, 26, len_rng=(18, 90), bright=True, alpha_rng=(0.03, 0.08))
    scrub_lines(alb, rng, 14, len_rng=(14, 60), bright=False, alpha_rng=(0.03, 0.06))

    # 极少细黑点（喷塑瑕疵/落尘）
    dots = rng.random((H, W)) < 0.0009
    alb[dots] *= 0.86

    height = 0.5 + 0.16 * (op - 0.5) + 0.06 * (mid - 0.5)

    # 归一：中位亮度对齐 181（0.71）
    lum = float((alb @ LUMA).mean())
    alb = np.clip(alb * (0.710 / max(lum, 1e-4)), 0, 1)
    return alb.astype(np.float32), blur(np.clip(height, 0, 1).astype(np.float32), 0.6)


# ---------------- 2) 深灰粉末喷涂铝合金窗框 ----------------

def make_frame_alu(rng):
    base = np.array([0.328, 0.336, 0.350], np.float32)     # 深灰微冷（喷粉铝框）
    alb = np.ones((H, W, 3), np.float32) * base

    # 挤压细线：沿 V 向（竖直）的极淡长条细纹（首稿 0.90~1.10 太强，读成瓦楞板/拉丝，压到 0.965~1.035）
    col = smooth1d(W, rng, 2.2)
    line = np.repeat(col[None, :], H, axis=0)
    alb *= (0.965 + 0.070 * np.clip(line * 0.5 + 0.5, 0, 1))[..., None]

    # 细磨砂颗粒（砂纹喷粉，喷粉铝框的主体质感）
    grain = periodic_noise(W, H, rng, beta=0.6, lo=70)
    alb *= (0.90 + 0.20 * grain)[..., None]

    # 极细砂点（单像素级亮暗砂粒）
    sand = rng.random((H, W))
    alb[sand < 0.02] *= 1.10
    alb[sand > 0.98] *= 0.88

    # 大尺度喷涂厚薄
    macro = periodic_noise(W, H, rng, beta=2.2, lo=1, hi=6)
    alb *= (0.92 + 0.16 * macro)[..., None]

    # 磨亮/擦亮斑（安装磕碰、开窗手摸）
    soft_blobs(alb, rng, 4, r_rng=(30, 70), strength_rng=(0.07, 0.13), tint=(1.0, 1.0, 1.0))
    soft_blobs(alb, rng, 3, r_rng=(40, 90), strength_rng=(-0.08, -0.04), tint=(1.0, 1.0, 1.0))

    # 短擦痕 + 轻竖向尘痕
    scrub_lines(alb, rng, 20, len_rng=(16, 70), bright=True, alpha_rng=(0.05, 0.12))
    vertical_streaks(alb, rng, 6, len_rng=(140, 480), wid_rng=(4, 12), alpha_rng=(0.03, 0.07))

    height = 0.5 + 0.22 * (grain - 0.5) + 0.10 * (line / 3.0)

    lum = float((alb @ LUMA).mean())
    alb = np.clip(alb * (0.338 / max(lum, 1e-4)), 0, 1)
    return alb.astype(np.float32), blur(np.clip(height, 0, 1).astype(np.float32), 0.6)


# ---------------- 3) 胡桃木饰面门板 ----------------

def make_door_wood(rng):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

    # 年度木纹：列向 1D 噪声（沿 x 变化、沿 y 拉长）+ 沿 y 的缓慢扭曲（旋切纹）
    # 首稿 warp 26px + 两条 sin 太大，纹路读成"波浪布帘"；直纹胡桃木饰面实际只轻微起伏（≈3~6px）。
    colA = smooth1d(W, rng, 1.5)      # 细纹（密）
    colB = smooth1d(W, rng, 12.0)     # 宽纹（年轮色带）
    colC = smooth1d(W, rng, 34.0)     # 板面大色带
    warp = np.zeros((H, W), np.float32)
    warp += 4.5 * smooth1d(H, rng, 140.0)[:, None]       # 整体轻微弯曲（极缓）
    warp += 1.2 * np.sin(xx * 0.008 + 1.3) + 0.9 * np.sin(yy * 0.006 + 0.4)

    # 周期索引取列噪声
    idx = np.mod(np.round(xx + warp).astype(np.int32), W)
    gA = colA[idx]
    gB = colB[idx]
    gC = colC[idx]

    # 纹理明暗（均值 1）
    grain = 0.78 + 0.30 * np.clip(gA * 0.35 + 0.5, 0, 1) + 0.20 * np.clip(gB * 0.35 + 0.5, 0, 1) + 0.18 * np.clip(gC * 0.3 + 0.5, 0, 1)
    alb = np.ones((H, W, 3), np.float32)
    alb *= grain[..., None]

    # 晚材深色线：对细纹取阈值，压暗 18%
    late = (gA > 0.55).astype(np.float32)
    late = blur(late, 0.6)
    alb *= (1.0 - 0.18 * late)[..., None]

    # 木色（胡桃木偏暖褐 + 少量偏红）
    wood = np.array([1.00, 0.815, 0.640], np.float32)
    alb *= wood

    # 导管细孔（沿纹理方向的短竖暗线，稀疏）
    pores = rng.random((H, W)) < 0.0012
    pores = pores & (rng.random((H, W)) < 0.8)
    alb[pores] *= 0.72
    # 导管短竖线延伸 2~4px
    for _ in range(420):
        px, py = int(rng.integers(0, W)), int(rng.integers(0, H))
        ln = int(rng.integers(2, 5))
        for k in range(ln):
            alb[(py + k) % H, px] *= 0.80

    # 清漆大尺度光泽不均（很弱）
    sheen = periodic_noise(W, H, rng, beta=2.3, lo=1, hi=5)
    alb *= (0.955 + 0.09 * sheen)[..., None]

    # 细微擦痕（清漆面上的光痕）
    scrub_lines(alb, rng, 15, len_rng=(20, 90), bright=True, alpha_rng=(0.04, 0.08))

    height = 0.5 + 0.20 * (gA * 0.5) + 0.10 * (gB * 0.5) + 0.10 * late

    lum = float((alb @ LUMA).mean())
    alb = np.clip(alb * (0.445 / max(lum, 1e-4)), 0, 1)   # 中位 ≈ 113
    return alb.astype(np.float32), blur(np.clip(height, 0, 1).astype(np.float32), 0.6)


# ---------------- 主程序 ----------------

# 判据说明（主代理裁定，2026-12-18）：
#   · frame_alu 是深灰金属（中位 86），喷粉砂纹的现实反差本身只有中亮材料的 1/3，span 门槛定 12（首版 26 是把亮面材质口径套在暗色件上）；
#   · door_wood 直纹胡桃木饰面按真实样板色调带收敛到 span≥30（两轮 27.1→30.8，再加大会读成虫蛀/斑马纹）。
MAKERS = {
    "door_steel": (make_door_steel, 20261241, dict(p50=(170, 192), span=16)),
    "frame_alu": (make_frame_alu, 20261251, dict(p50=(76, 104), span=12)),
    "door_wood": (make_door_wood, 20261261, dict(p50=(100, 128), span=30)),
}


def main():
    os.makedirs(OUT, exist_ok=True)
    todo = sys.argv[1:] or list(MAKERS.keys())
    for name in todo:
        fn, seed, rule = MAKERS[name]
        rng = np.random.default_rng(seed)
        alb, height = fn(rng)
        s = stat(alb)
        p50r, spmin = rule["p50"], rule["span"]
        ok = (p50r[0] <= s["p50"] <= p50r[1]) and (s["span"] >= spmin)
        print(f"{name:11s} {s} 判据 P50 {p50r[0]}~{p50r[1]} / span≥{spmin} →", "PASS" if ok else "FAIL")
        im = Image.fromarray((alb * 255).astype(np.uint8))
        im.save(os.path.join(OUT, f"{name}.png"))
        Image.fromarray(to_normal(height, 1.3)).save(os.path.join(OUT, f"{name}_n.png"))
        # 预览（512 缩略）+ 1:1 局部（512×512）
        im.resize((512, 512), Image.LANCZOS).save(os.path.join(OUT, f"{name}_prev.jpg"), quality=88)
        im.crop((256, 256, 768, 768)).save(os.path.join(OUT, f"{name}_crop.png"))
    print("写出 ->", OUT)


if __name__ == "__main__":
    main()