# -*- coding: utf-8 -*-
"""
R567 地面材质扩充：在 R566 七组之外再补两个变体，填满 city 的地面池（road / sidewalk / plaza 各 3 项）。
  · ground_asphalt_c  —— 「新补过的沥青」：细粒黑沥青（官方 blacktop_ext_03 基底）+ 蛇形灌缝带（tar snake）
  · ground_sidewalk_c —— 「现浇水泥方板」：4×4 大块混凝土板 + 伸缩缝 + 板内细裂 + 口香糖/污渍（程序生成）

为什么要有变体：R526 的地面池纪律要求同类 ≥3 变体、单项占比 ≤28%；
另起脚本（自带 rng 种子）是为了不动 R566 的随机序列，已入库的 7 张一字节都不变。
输出：D:\\L4D2_Work\\_r566_ground\\asphalt_c.png / sidewalk_c.png（+ _n）
"""
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_r566_ground as g  # noqa: E402

W = H = g.W


def asphalt_c(rng):
    """细粒黑沥青 + 蛇形灌缝带：像是刚补过缝的城市次干道"""
    alb = g.flatten(g.flatten(g.load("materials_concrete_blacktop_ext_03.png")))
    alb = g.grade(alb, 56, sat=0.92)
    # 蛇形灌缝带：3~4 条横贯全图的黑色胶带，宽 7~11px。
    # 路径用「随机游走 + 周期平滑」—— 不能用正弦：等幅等频的 sine 一看就是画出来的。
    for _ in range(int(rng.integers(3, 5))):
        y0 = rng.uniform(0, H)
        steps = rng.standard_normal(W) * 5.0
        k = np.exp(-0.5 * (np.arange(-60, 61) / 22.0) ** 2)
        k /= k.sum()
        path = np.convolve(np.concatenate([steps[-60:], steps, steps[:60]]), k, mode="valid")  # 周期平滑，长度 = W
        path = np.cumsum(path) * 0.06
        ys = (y0 + path - path.min()) % H
        w = int(rng.integers(4, 6))
        for x in range(W):
            y = int(ys[x]) % H
            for d in range(-w, w + 1):
                f = 1.0 - 0.55 * (abs(d) / max(w, 1)) ** 1.4
                alb[(y + d) % H, x] *= (1.0 - f) + f * 0.30
    # 细裂：1 条
    y, x = int(rng.integers(0, H)), int(rng.integers(0, W))
    ang = rng.random() * 6.283
    for _ in range(int(rng.integers(180, 320))):
        ang += (rng.random() - 0.5) * 0.5
        y = int(y + np.sin(ang) * 1.2) % H
        x = int(x + np.cos(ang)) % W
        alb[y, x] *= 0.55
    alb = g.oil_stains(alb, rng, (1, 3), 0.20)
    return g.grade(alb, 56, sat=0.92)


def sidewalk_c(rng):
    """现浇水泥方板：4×4 大板（每板 256px≈1.2m），伸缩缝 + 板内色差 + 细裂 + 口香糖"""
    base = np.array([0.565, 0.558, 0.540], np.float32)
    # 大尺度（周期）：只留很轻的"雨洗 / 积灰"倾向 —— 云斑太重会像发霉
    n1 = g.fbm(W, H, rng, 3, 3)
    n2 = g.fbm(W, H, rng, 7, 12)
    alb = base[None, None, :] * (0.955 + 0.09 * n1)[..., None] * (0.965 + 0.07 * n2)[..., None]
    # 每块板独立冷暖/明度（±3.5%）
    P = 256
    for py in range(4):
        for px in range(4):
            t = 1.0 + rng.uniform(-0.035, 0.035)
            w = np.array([1.0, rng.uniform(0.995, 1.004), rng.uniform(0.985, 1.0)], np.float32)
            alb[py * P:(py + 1) * P, px * P:(px + 1) * P] *= t * w
    # 细颗粒（骨料感）+ 扫帚拉毛：横向细纹（每行一个极轻的亮度偏移）
    alb *= (0.95 + 0.10 * g.fbm(W, H, rng, 5, 64))[..., None]
    broom = (rng.random((H, 1)) - 0.5) * 0.04
    alb *= (1.0 + broom)[..., None]
    # 伸缩缝：横竖各 4 道，2px 深缝（×0.40）+ 缝边 1px 倒角受光（×1.06）+ 缝内积灰两侧渐脏
    for k in range(4):
        p = k * P
        for dx in range(-3, 4):
            pass
        alb[:, max(0, p - 2):p + 2] *= 0.40
        alb[:, (p + 2) % W] *= 1.07
        alb[max(0, p - 2):p + 2, :] *= 0.40
        alb[(p + 2) % H, :] *= 1.07
    # 缝边积灰带：沿缝两侧 14px 渐淡压暗 8%
    for k in range(4):
        p = k * P
        for d in range(1, 27):
            f = (1 - d / 27.0) * 0.16
            alb[:, (p + d) % W] *= (1 - f)
            alb[:, (p - d) % W] *= (1 - f)
            alb[(p + d) % H, :] *= (1 - f)
            alb[(p - d) % H, :] *= (1 - f)
    # 细裂：3 条，1px，×0.72
    for _ in range(3):
        y, x = int(rng.integers(0, H)), int(rng.integers(0, W))
        ang = rng.random() * 6.283
        for _ in range(int(rng.integers(120, 280))):
            ang += (rng.random() - 0.5) * 0.5
            y = int(y + np.sin(ang) * 1.2) % H
            x = int(x + np.cos(ang)) % W
            alb[y, x] *= 0.74
    # 口香糖：6~10 个，深灰小圆
    for _ in range(int(rng.integers(6, 11))):
        cy, cx = int(rng.integers(0, H)), int(rng.integers(0, W))
        r = int(rng.integers(3, 6))
        yy, xx = np.arange(H)[:, None], np.arange(W)[None, :]
        d = np.sqrt((yy - cy) ** 2 + (xx - cx) ** 2)
        alb = alb * (1 - 0.35 * (d < r)[..., None].astype(np.float32))
    # 污渍：4~6 片淡油渍
    for _ in range(int(rng.integers(4, 7))):
        m = g.blob_mask(rng, radius=110, seed_res=7, thr=0.54, soft=2.5)
        alb = alb * (1 - 0.16 * m[..., None] * np.array([1.0, 0.97, 0.90], np.float32)[None, None, :])
    return g.grade(alb, 120, sat=0.95)


JOBS = [("asphalt_c", asphalt_c, 2.3, 0.0028), ("sidewalk_c", sidewalk_c, 2.0, 0.0020)]
GATE = {"asphalt_c": (45, 40, 72), "sidewalk_c": (45, 100, 148)}


def main():
    rng = np.random.default_rng(20261220)
    ok = True
    for name, fn, strength, grain in JOBS:
        alb = fn(rng)
        g.save(name, alb, rng, strength, grain)
        s = g.stats(alb)
        span_min, p50_lo, p50_hi = GATE[name]
        passed = s["span"] >= span_min and p50_lo <= s["p50"] <= p50_hi
        ok &= passed
        print(f"{name:12s} {s}  {'PASS' if passed else 'FAIL'}", flush=True)
    print("总判定:", "全 PASS" if ok else "有 FAIL")


if __name__ == "__main__":
    main()




