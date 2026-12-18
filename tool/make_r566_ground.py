# -*- coding: utf-8 -*-
"""
R566 地面材质 v3：以官方照片贴图为基底 + 自绘构造叠加（主代理裁定）
为什么改路线：v1/v2 纯程序生成，目检判定「噪声感重、像霉斑/撒盐」，达不到写实要求。
按用户「先学，再模仿，再去做」的要求，改用本机已安装的官方贴图作真实基底（只读取、不作分发内容），
在其上补做裂缝、补丁、油污、落叶、缝内积灰这些「真实存在但官方图里不一定有」的构造，
法线由照片亮度高通推导 + 微颗粒叠加，保证凹凸与实际图案对应。

输入：D:\\L4D2_Work\\_r566_ground\\official\\*.png（vpk_grab.py 从 pak01 导出）
输出：D:\\L4D2_Work\\_r566_ground\\*.png
"""
import os
import numpy as np
from PIL import Image, ImageFilter

W = H = 1024
OUT = r"D:\L4D2_Work\_r566_ground"
OFF = os.path.join(OUT, "official")
LUMA = np.array([0.299, 0.587, 0.114], np.float32)


def load(name, size=(W, H)):
    """读官方导出图并缩放到工作尺寸（Lanczos，保细节）"""
    img = Image.open(os.path.join(OFF, name)).convert("RGB").resize(size, Image.LANCZOS)
    return np.asarray(img).astype(np.float32) / 255.0


def fbm(w, h, rng, octaves=5, base=4, gain=0.5):
    """分形噪声"""
    total = np.zeros((h, w), np.float32)
    amp, norm, res = 1.0, 0.0, base
    for _ in range(octaves):
        small = (rng.random((res, res)) * 255).astype(np.uint8)
        total += amp * (np.asarray(Image.fromarray(small).resize((w, h), Image.BICUBIC)).astype(np.float32) / 255.0)
        norm += amp
        amp *= gain
        res = min(res * 2, 256)
    total /= norm
    total -= total.min()
    return total / max(total.max(), 1e-6)


def blur(a, r):
    """掩膜模糊（借 PIL）"""
    img = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    return np.asarray(img.filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255.0


def flatten(alb, radius=180):
    """去掉照片里自带的大尺度光照：按模糊明度做除法，只保留细构造。
    不平掉的话，同一张贴图铺多了就是"一块块亮斑"，比噪声更假。"""
    lum = alb @ LUMA
    base = blur(lum, radius)
    base = np.maximum(base, 1e-3)
    target = float(np.median(base))
    alb = alb * (target / base)[..., None]
    return np.clip(alb, 0, 1)


def grade(alb, p50_target, sat=1.0):
    """按目标中位灰阶回标定，并可选降饱和（避免照片偏色被放大）"""
    lum = alb @ LUMA
    p50 = np.percentile(lum, 50)
    alb = alb * (p50_target / 255.0 / max(p50, 1e-6))
    if sat != 1.0:
        g = (alb @ LUMA)[..., None]
        alb = g + (alb - g) * sat
    # 高光滚降：超过 0.78 的部分压缩，防止亮部被推到纯白（大片死白最显假）
    over = np.maximum(alb - 0.78, 0.0)
    alb = np.minimum(alb, 0.78) + 0.08 * (1.0 - np.exp(-over / 0.08))
    return np.clip(alb, 0, 1)


def normal_from_photo(alb, rng, strength=2.2, grain=0.0025):
    """由照片亮度推导高度：细尺度高频当凹凸，再叠微颗粒；照片上的裂缝/石子会自然带出法线"""
    lum = alb @ LUMA
    fine = lum - blur(lum, 1.2)
    mid = blur(lum, 1.2) - blur(lum, 4.0)
    height = fine * 0.6 + mid * 0.5 + fbm(W, H, rng, 5, 64) * grain
    gy, gx = np.gradient(height)
    nx, ny, nz = -gx * strength, gy * strength, np.ones_like(height)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    rgb = np.stack([nx / ln * 0.5 + 0.5, ny / ln * 0.5 + 0.5, nz / ln * 0.5 + 0.5], axis=-1)
    return (np.clip(rgb, 0, 1) * 255).astype(np.uint8)


def stats(alb):
    """明度分位"""
    lum = alb @ LUMA
    q = np.percentile(lum, [5, 50, 95])
    return dict(mean=round(float(lum.mean() * 255), 1), p50=round(float(q[1] * 255), 1),
                span=round(float((q[2] - q[0]) * 255), 1))


def blob_mask(rng, radius=90, seed_res=6, thr=0.52, soft=2.5):
    """不规则斑块（噪声阈值切形再羽化）"""
    m = (fbm(W, H, rng, 4, seed_res) > thr).astype(np.float32)
    m = blur(blur(m, soft), radius / 6.0)
    return np.clip((m - m.min()) / max(m.max() - m.min(), 1e-6), 0, 1)


def oil_stains(alb, rng, n=(3, 6), dark=0.42):
    """油污：中心更黑、边缘不规则"""
    for _ in range(int(rng.integers(*n))):
        m = blob_mask(rng, radius=80, seed_res=8, thr=0.50, soft=2.0)
        alb = alb * (1 - dark * m[..., None])
    return alb


def leaf_litter(alb, rng, clusters=(40, 70)):
    """落叶碎屑：暖褐短线，成簇"""
    for _ in range(int(rng.integers(*clusters))):
        cy, cx = int(rng.integers(0, H)), int(rng.integers(0, W))
        for _ in range(int(rng.integers(3, 6))):
            y = (cy + int(rng.integers(-8, 9))) % H
            x = (cx + int(rng.integers(-8, 9))) % W
            ln, ang = int(rng.integers(5, 12)), rng.random() * 3.14
            tone = 0.28 + 0.20 * rng.random()
            col = np.array([tone * 1.5, tone * 1.05, tone * 0.62], np.float32)
            for t in range(ln):
                yy = int(y + np.sin(ang) * t) % H
                xx = int(x + np.cos(ang) * t) % W
                alb[yy, xx] = np.clip(col * (0.9 + 0.2 * rng.random()), 0, 1)
    return alb


def save(name, alb, rng, strength=2.2, grain=0.0025):
    """落盘 albedo 与法线"""
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray((np.clip(alb, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, name + ".png"))
    Image.fromarray(normal_from_photo(alb, rng, strength, grain)).save(os.path.join(OUT, name + "_n.png"))


# ---------- 各路材质 ----------

def asphalt_a(rng):
    """裂得比较厉害的沥青路（官方 blacktop_ext_01 作基底）"""
    alb = flatten(flatten(load("materials_concrete_blacktop_ext_01.png")))
    alb = grade(alb, 64, sat=0.92)
    alb = oil_stains(alb, rng, (1, 3), 0.24)          # 只留 1~2 处小面积油污，别做成大片黑云
    # 轮迹：沿一个方向拉长的低频明暗（真实车辙磨亮）
    wear = blur(fbm(W, H, rng, 2, 2), 24)
    alb = alb * (0.97 + 0.06 * wear)[..., None]
    # 补两条裂缝：宽 2px、缝底压到 0.35 倍，缝口留一线亮（真实裂缝的口沿）
    for _ in range(2):
        y, x = int(rng.integers(0, H)), int(rng.integers(0, W))
        ang = rng.random() * 6.283
        for _ in range(int(rng.integers(8, 16))):
            ang += (rng.random() - 0.5) * 0.8
            ln = int(rng.integers(30, 80))
            ny, nx = int(y + np.sin(ang) * ln) % H, int(x + np.cos(ang) * ln) % W
            n = max(abs(ny - y), abs(nx - x)) + 1
            for i in range(n):
                yo = int(y + (ny - y) * i / n) % H
                xo = int(x + (nx - x) * i / n) % W
                alb[yo, xo] *= 0.35
                for dd in range(-4, 5):                     # 灌缝沥青带：比裂缝宽，整条压暗
                    alb[yo, (xo + dd) % W] *= 0.72
                alb[yo, (xo + 5) % W] = np.clip(alb[yo, (xo + 5) % W] * 1.20, 0, 1)
            y, x = ny, nx
    return grade(alb, 66, sat=0.95)


def asphalt_b(rng):
    """骨料外露的旧沥青（官方 blacktop_ext_02 作基底），带挖补"""
    alb = flatten(flatten(load("materials_concrete_blacktop_ext_02.png")))
    alb = grade(alb, 58, sat=0.90)
    # 挖补：矩形噪声切边，补丁内平整略深，边缘一圈接缝胶更黑
    for _ in range(int(rng.integers(1, 3))):
        m = (blob_mask(rng, radius=110, seed_res=3, thr=0.55, soft=2.5) > 0.6).astype(np.float32)
        m = blur(m, 2.0)
        alb = alb * (1 - 0.16 * m[..., None])
        ring = np.clip((blur(m, 4.0) - m) * 3, 0, 1)
        alb = alb * (1 - 0.20 * ring[..., None])
    alb = oil_stains(alb, rng, (1, 3), 0.22)
    return grade(alb, 60, sat=0.92)


def sidewalk_a(rng):
    """砖铺人行道（官方 brick_floor_01 人字砖作基底），补缝内积灰与口香糖"""
    alb = flatten(flatten(load("materials_brick_brick_floor_01.png")))
    alb = grade(alb, 122, sat=0.95)
    # 缝内积灰：把暗部（缝）再压一点，并沿缝加一层脏
    lum = alb @ LUMA
    joints = np.clip((0.34 - lum) / 0.34, 0, 1)
    alb = alb * (1 - 0.18 * blur(joints, 2.0)[..., None])
    # 污渍与口香糖
    for _ in range(int(rng.integers(4, 7))):
        m = blob_mask(rng, radius=100, seed_res=7, thr=0.54, soft=2.5)
        alb = alb * (1 - 0.22 * m[..., None] * np.array([1.0, 0.97, 0.90], np.float32)[None, None, :])
    for _ in range(int(rng.integers(6, 11))):
        gy, gx = int(rng.integers(0, H)), int(rng.integers(0, W))
        r = int(rng.integers(3, 6))
        yy, xx = np.arange(H)[:, None], np.arange(W)[None, :]
        d = np.sqrt((yy - gy) ** 2 + (xx - gx) ** 2)
        alb = alb * (1 - 0.50 * (d < r)[..., None].astype(np.float32))
    return grade(alb, 120, sat=0.95)


def sidewalk_b(rng):
    """同一套人字砖，转 90° 并整体压暗、加更多落叶与泥污，作为第二变体"""
    alb = flatten(flatten(load("materials_brick_brick_floor_01.png")))
    alb = np.rot90(alb).copy()
    alb = grade(alb, 108, sat=0.88)
    for _ in range(int(rng.integers(6, 10))):
        m = blob_mask(rng, radius=120, seed_res=6, thr=0.50, soft=3.0)
        alb = alb * (1 - 0.26 * m[..., None] * np.array([1.0, 0.95, 0.86], np.float32)[None, None, :])
    alb = leaf_litter(alb, rng, (25, 45))
    return grade(alb, 110, sat=0.90)


def crosswalk(rng):
    """斑马线：官方细沥青 blacktop_ext_03 基底 + 自绘旧白漆（边缘啃噬、漆面干裂）"""
    alb = flatten(flatten(load("materials_concrete_blacktop_ext_03.png")))
    alb = grade(alb, 62, sat=0.92)
    paint = np.array([0.720, 0.715, 0.695], np.float32)
    stripe_w, gap = 104, 118
    xx = np.arange(W)[None, :]
    mask = ((xx % (stripe_w + gap)) < stripe_w).astype(np.float32)
    mask = mask * (fbm(W, H, rng, 8, 128)   > 0.60).astype(np.float32)     # 边缘细口啃噬
    mask = blur(mask, 1.6)
    # 漆层 inherits 底材明暗：薄漆会透出沥青颗粒，避免"涂白纸"
    base_lum = (alb @ LUMA)[..., None]
    layer = paint * (0.72 + 0.36 * base_lum) * (0.94 + 0.10 * fbm(W, H, rng, 7, 40))[..., None]
    alb = alb * (1 - mask[..., None]) + layer * mask[..., None]
    # 条纹之间积灰、轮迹压暗
    alb = alb * (1 - 0.14 * blur(1 - mask, 3)[..., None])
    alb = alb * (0.94 + 0.10 * blur(fbm(W, H, rng, 2, 3), 26))[..., None]
    return grade(alb, 148, sat=0.94)


def curb(rng):
    """路缘石：花岗岩预制条石（程序生成——官方 curba 是横向条带，纵向拉伸会糊，
    这里改用分级骨料 + 段缝 + 上棱磕碰 + 根部积土，结构比拉伸照片可信）"""
    base = np.array([0.475, 0.468, 0.455], np.float32)
    g1, g2 = fbm(W, H, rng, 7, 24), fbm(W, H, rng, 4, 5)
    alb = base[None, None, :] * (0.88 + 0.22 * g1)[..., None] * (0.92 + 0.16 * g2)[..., None]
    # 花岗岩颗粒：两级，亮石子少（只改局部小窗，不做全图距离，1 万颗也很快）
    dens = fbm(W, H, rng, 3, 4)
    for count, rlo, rhi, blo, bhi in ((24000, 0, 1, 0.26, 0.66), (3500, 1, 2, 0.20, 0.52)):
        ys, xs = rng.integers(0, H, count), rng.integers(0, W, count)
        keep = rng.random(count) < (0.35 + 0.65 * dens[ys, xs])
        for y, x in zip(ys[keep], xs[keep]):
            r = int(rng.integers(rlo, rhi + 1))
            b = blo + (bhi - blo) * (rng.random() ** 1.6)
            tint = np.array([b, b * 0.98, b * 0.95], np.float32)
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    if dy * dy + dx * dx > r * r + 1:
                        continue
                    yy, xx = (y + dy) % H, (x + dx) % W
                    fal = 1.0 - 0.45 * (dy * dy + dx * dx) / max(r * r, 1)
                    alb[yy, xx] = alb[yy, xx] * (1 - 0.7 * fal) + tint * (0.7 * fal)
    # 段缝：每 256px 一道，缝里塞土、缝边倒角
    for k in range(1, W // 256 + 1):
        p = (k * 256) % W
        alb[:, max(0, p - 7):p] *= 0.30
        alb[:, p:p + 2] += 0.05
    # 上棱磕碰
    for _ in range(int(rng.integers(16, 24))):
        x = int(rng.integers(0, W))
        d = int(rng.integers(3, 10))
        a, b = max(0, x - 4), min(W, x + 4)
        alb[:d, a:b] *= 0.62
    # 顶面磨光 + 根部积土
    top = np.clip(1 - np.arange(H)[:, None] / (H * 0.10), 0, 1)
    alb = alb * (1 + 0.06 * top[..., None])
    ramp = np.linspace(1, 0, H)[:, None] ** 3
    alb = alb * (1 - 0.46 * ramp[..., None] * np.array([1.0, 0.94, 0.84], np.float32)[None, None, :])
    return grade(alb, 112, sat=0.94)


def ground_dirt(rng):
    """行道土带：官方 roaddirt03 基底，压掉过绿、补落叶与湿土斑"""
    alb = flatten(flatten(load("materials_nature_roaddirt03.png")))
    # 压绿：把 G 通道往明度拉
    g = (alb @ LUMA)[..., None]
    alb = g + (alb - g) * 0.45
    alb = grade(alb, 78, sat=0.85)
    for _ in range(int(rng.integers(3, 6))):
        m = blob_mask(rng, radius=130, seed_res=4, thr=0.52, soft=3.0)
        alb = alb * (1 - 0.26 * m[..., None] * np.array([0.95, 0.97, 1.0], np.float32)[None, None, :])
    alb = leaf_litter(alb, rng, (60, 95))
    return grade(alb, 80, sat=0.88)


JOBS = [("asphalt_a", asphalt_a, 2.4, 0.0030), ("asphalt_b", asphalt_b, 2.4, 0.0030),
        ("sidewalk_a", sidewalk_a, 2.0, 0.0020), ("sidewalk_b", sidewalk_b, 2.0, 0.0020),
        ("crosswalk", crosswalk, 2.2, 0.0025), ("curb", curb, 2.2, 0.0020),
        ("ground_dirt", ground_dirt, 2.0, 0.0035)]

GATE = {"asphalt_a": (45, 40, 72), "asphalt_b": (45, 32, 62), "sidewalk_a": (45, 100, 140),
        "sidewalk_b": (45, 95, 135), "crosswalk": (55, 130, 185), "curb": (45, 100, 140),
        "ground_dirt": (50, 70, 108)}


def main():
    rng = np.random.default_rng(20261218)
    allok = True
    for name, fn, strength, grain in JOBS:
        alb = fn(rng)
        save(name, alb, rng, strength, grain)
        s = stats(alb)
        span_min, lo, hi = GATE[name]
        ok = s["span"] >= span_min and lo <= s["p50"] <= hi
        allok &= ok
        print(f"{name:12s} {s}  {'PASS' if ok else 'FAIL'}", flush=True)
    print("总判定:", "全 PASS" if allok else "有 FAIL")


if __name__ == "__main__":
    main()







