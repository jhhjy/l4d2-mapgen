# -*- coding: utf-8 -*-
"""
R565-HQ 材质生成器（主代理亲自版）
目标：解决"墙面像塑料/像贴纸"的根因——灰度跨度太窄、缺构造线阴影、缺微观颗粒、缺真实不均匀性。
产出：brick / facade_concrete / roof / shopfront / window_glass / curtain_glass 六组 albedo(PNG) + 法线(PNG)
口径：1024x1024，albedo 为 sRGB，法线为切线空间（DirectX 风格，G 通道向下）
说明：所有"层次"都来自可信的物理构造（砖缝、板缝、对拉孔、雨痕、锈迹、框料内凹），不是简单拉对比度。
"""
import os
import math
import numpy as np
from PIL import Image, ImageFilter

W = H = 1024
OUT = r"D:\L4D2_Work\_r565_mat\previews_hq"


# ---------- 基础工具 ----------

def rand_field(w, h, res, rng):
    """低分辨率随机场双三次放大，用作噪声基底"""
    small = (rng.random((res, res)) * 255).astype(np.uint8)
    img = Image.fromarray(small).resize((w, h), Image.BICUBIC)
    return np.asarray(img).astype(np.float32) / 255.0


def fbm(w, h, rng, octaves=5, base=4, gain=0.5):
    """分形噪声：多倍频叠加，模拟砂粒/污渍的多尺度细节"""
    total = np.zeros((h, w), np.float32)
    amp, norm, res = 1.0, 0.0, base
    for _ in range(octaves):
        total += amp * rand_field(w, h, res, rng)
        norm += amp
        amp *= gain
        res = min(res * 2, 256)
    total /= norm
    total -= total.min()
    total /= max(total.max(), 1e-6)
    return total


def blur(a, r):
    """numpy 数组高斯模糊（借 PIL 实现）"""
    img = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    return np.asarray(img.filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255.0


def to_normal(height, strength=2.0):
    """高度场转切线空间法线（DirectX 风格：G 向下，适配 Source $bumpmap）"""
    gy, gx = np.gradient(height)
    nx = -gx * strength
    ny = gy * strength  # 注意：这里保留屏幕向下方向，导出时按 Source 习惯写 G
    nz = np.ones_like(nx)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx, ny, nz = nx / ln, ny / ln, nz / ln
    rgb = np.stack([(nx * 0.5 + 0.5), (ny * 0.5 + 0.5), (nz * 0.5 + 0.5)], axis=-1)
    return (np.clip(rgb, 0, 1) * 255).astype(np.uint8)


def weather(alb, rng, lo=0.74, hi=1.16, target=None, res=3):
    """大尺度风化：用极低频噪声给整面材质分级明暗（真实建筑的脏污与泛白都是大块的），
    再按目标中位明度回标定，避免越改越暗。"""
    f = fbm(alb.shape[1], alb.shape[0], rng, 2, res)
    field = lo + (hi - lo) * f
    out = alb * field[..., None]
    if target is not None:
        lum = out @ np.array([0.299, 0.587, 0.114], np.float32)
        mid = np.percentile(lum, 50)
        if mid > 1e-6:
            out = out * (target / mid)
    return np.clip(out, 0, 1)

def save(name, rgb, height, strength=2.0):
    """写 albedo 与法线两张 PNG"""
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, name + ".png"))
    Image.fromarray(to_normal(height, strength)).save(os.path.join(OUT, name + "_n.png"))


def stats(rgb):
    """回算明度分位，供判据表使用"""
    lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
    q = np.percentile(lum, [5, 50, 95])
    return dict(mean=float(lum.mean() * 255), p5=float(q[0] * 255),
                p50=float(q[1] * 255), p95=float(q[2] * 255), span=float((q[2] - q[0]) * 255))


# ---------- 1. 砖墙 ----------

def make_brick(rng):
    BH, J, BW = 46, 6, 148          # 砖高、灰缝宽、砖长（像素）；对应真实 210x55x10mm 左右
    ROW = BH + J
    alb = np.zeros((H, W, 3), np.float32)
    height = np.zeros((H, W), np.float32)

    # 灰浆底：暖灰（不要偏绿/偏蓝），细砂噪声
    mortar = np.array([0.520, 0.492, 0.448], np.float32)
    grain = fbm(W, H, rng, 6, 8)
    alb[:] = mortar[None, None, :] * (0.86 + 0.26 * grain)[..., None]
    height[:] = 0.0

    # 砖色板：整体降饱和（真实砖偏哑光砖红，不是橙红），并保留浅/深砖
    def desat(c, k=0.28):
        """向自身明度回混，降低饱和度，避免"塑料橙红" """
        l = 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
        return tuple(c[i] * (1 - k) + l * k for i in range(3))

    palettes = [desat(c) for c in [
        (0.62, 0.36, 0.27), (0.66, 0.41, 0.31), (0.55, 0.31, 0.24),
        (0.70, 0.46, 0.35), (0.50, 0.29, 0.23),
    ]]
    special_buff = desat((0.66, 0.57, 0.47), 0.10)   # 泛碱浅砖
    special_dark = desat((0.36, 0.21, 0.17), 0.20)   # 过火深砖

    rows = int(math.ceil(H / ROW)) + 1
    for r in range(rows):
        y0 = r * ROW
        # 每层错缝 + 轻微错位抖动，避免机械对齐
        off = (0 if r % 2 == 0 else -(BW + J) // 2) + int(rng.integers(-3, 4))
        cols = int(math.ceil(W / (BW + J))) + 2
        for c in range(cols):
            x0 = off + c * (BW + J)
            # 砖块尺寸轻微抖动（真实砌体不会一模一样）
            bw = BW + int(rng.integers(-2, 3))
            bh = BH + int(rng.integers(-1, 2))
            xs, xe = max(0, x0), min(W, x0 + bw)
            ys, ye = max(0, y0), min(H, y0 + bh)
            if xs >= xe or ys >= ye:
                continue
            # 选色：92% 常规砖，4% 浅砖，4% 深砖
            p = rng.random()
            if p < 0.04:
                base = np.array(special_buff, np.float32)
            elif p < 0.08:
                base = np.array(special_dark, np.float32)
            else:
                base = np.array(palettes[int(rng.integers(0, len(palettes)))], np.float32)
            # 单砖明度抖动 ±8 灰阶，保证相邻砖能看出差别
            base = base * (1.0 + rng.uniform(-0.10, 0.10))
            # 砖面颗粒：粗糙度 + 轻微横向拉丝
            surf = fbm(xe - xs, ye - ys, rng, 5, 6)
            surf = 0.86 + 0.28 * surf
            alb[ys:ye, xs:xe] = base * surf[..., None]
            # 高度：砖面高，边缘靠模糊形成倒角
            height[ys:ye, xs:xe] = 1.0
            # 上下棱边：上缘受光提亮、下缘压暗，单靠 albedo 也能读出砌块厚度
            alb[ys, xs:xe] *= 1.18
            alb[min(H - 1, ye - 1), xs:xe] *= 0.78
            # 缺角/掉皮：30% 的砖在边缘抠掉小块
            if rng.random() < 0.30:
                cy = int(rng.integers(ys + 2, max(ys + 3, ye - 2)))
                cx = int(rng.integers(xs + 2, max(xs + 3, xe - 2)))
                rr = int(rng.integers(2, 5))
                yy, xx = np.ogrid[max(0, cy - rr):min(H, cy + rr), max(0, cx - rr):min(W, cx + rr)]
                mask = (yy - cy) ** 2 + (xx - cx) ** 2 <= rr * rr
                alb[max(0, cy - rr):min(H, cy + rr), max(0, cx - rr):min(W, cx + rr)][mask] *= 0.72
                height[max(0, cy - rr):min(H, cy + rr), max(0, cx - rr):min(W, cx + rr)][mask] *= 0.35

    # 倒角：高度场模糊后转法线，再用它给灰缝压暗（AO），这是"立体感"的关键
    height_b = blur(height, 2)
    ao = 0.72 + 0.28 * height_b
    alb *= ao[..., None]

    # 泛碱/雨水痕：低频白雾，只出现在部分区域
    haze = fbm(W, H, rng, 3, 3)
    eff = np.clip((haze - 0.62) / 0.38, 0, 1) * 0.18
    alb = alb * (1 - eff[..., None]) + 0.86 * eff[..., None]

    # 全墙污渍：低频暗斑，避免整面均匀
    dirt = fbm(W, H, rng, 4, 2)
    alb *= (0.88 + 0.20 * dirt)[..., None]
    # 大尺度褪色/积尘分区：让整面墙有明暗关系，而不是一层均匀砖色
    alb = weather(alb, rng, 0.76, 1.20, target=0.470)
    return alb, blur(height, 1.5)


# ---------- 2. 预制混凝土板外立面 ----------

def make_facade(rng):
    P = 256                      # 单块预制板边长（4x4 共 16 块）
    base = np.array([0.585, 0.578, 0.560], np.float32)   # 中位明度约 150
    grain = fbm(W, H, rng, 6, 8)
    alb = base * (0.92 + 0.16 * grain)[..., None]
    height = np.ones((H, W), np.float32)

    # 板间色差：每块板独立偏明/偏暖，肉眼能分出板缝
    n = W // P
    for py in range(n):
        for px in range(n):
            tint = 1.0 + rng.uniform(-0.06, 0.06)
            warm = np.array([1.0, rng.uniform(0.99, 1.01), rng.uniform(0.97, 1.0)], np.float32)
            ys, xs = py * P, px * P
            alb[ys:ys + P, xs:xs + P] *= tint * warm

    # 板缝：暗线 3px + 缝下 1px 高光，形成"板是分块的"这一读感
    seam = np.zeros((H, W), bool)
    for py in range(n + 1):
        y = min(H - 1, py * P)
        alb[max(0, y - 1):y + 2, :] *= 0.48
        height[max(0, y - 1):y + 2, :] = 0.0
        if y + 3 < H:
            alb[y + 3, :] *= 1.12
        seam[max(0, y - 1):y + 2, :] = True
    for px in range(n + 1):
        x = min(W - 1, px * P)
        alb[:, max(0, x - 1):x + 2] *= 0.52
        height[:, max(0, x - 1):x + 2] = 0.0
        if x + 3 < W:
            alb[:, x + 3] *= 1.10
        seam[:, max(0, x - 1):x + 2] = True

    # 对拉螺栓孔：圆形凹孔（内壁暗、下缘亮、孔周淡锈），每块板 2x2
    for py in range(n):
        for px in range(n):
            for fy in (0.30, 0.72):
                for fx in (0.28, 0.72):
                    cy = int(py * P + fy * P)
                    cx = int(px * P + fx * P)
                    r = 7
                    yy, xx = np.mgrid[-r - 4:r + 5, -r - 4:r + 5]
                    d = np.sqrt(xx ** 2 + yy ** 2)
                    ys0, xs0 = cy - r - 4, cx - r - 4
                    if ys0 < 0 or xs0 < 0 or ys0 + yy.shape[0] > H or xs0 + yy.shape[1] > W:
                        continue
                    hole = d <= r
                    ring = (d > r) & (d <= r + 2)
                    sub = alb[ys0:ys0 + yy.shape[0], xs0:xs0 + xx.shape[1]]
                    sub[hole] *= 0.45                       # 孔内暗
                    sub[ring] *= 0.88                       # 孔壁转折
                    sub[ring & (yy > 0)] *= 1.10            # 孔下缘受光
                    hh = height[ys0:ys0 + yy.shape[0], xs0:xs0 + xx.shape[1]]
                    hh[hole] = 0.0
                    hh[ring] = 0.5
                    # 孔周淡锈渍
                    stain = (d > r + 2) & (d <= r + 9)
                    sub[stain] *= np.array([0.97, 0.93, 0.88], np.float32)

    # 竖向雨痕：窄、顶部起、向下渐变淡出、边缘羽化，只覆盖部分位置
    for _ in range(46):
        sx = int(rng.integers(0, W))
        sw = int(rng.integers(6, 34))
        sy = int(rng.integers(0, 4)) * P + int(rng.integers(0, 26))
        sl = int(rng.integers(140, 620))
        y0, y1 = sy, min(H, sy + sl)
        x0, x1 = max(0, sx - sw // 2), min(W, sx + sw // 2)
        if x1 - x0 < 2:
            continue
        ramp = np.linspace(1.0, 0.0, y1 - y0)[:, None] ** 1.4      # 向下渐隐
        horiz = np.hanning(x1 - x0)[None, :]                        # 横向羽化
        a = ramp * horiz * rng.uniform(0.25, 0.55)
        patch = alb[y0:y1, x0:x1]
        patch *= (1.0 - a[..., None] * 0.22)

    # 大尺度风化：整片发灰/发白的区域，跨越几十块板，提高明度层次
    alb = weather(alb, rng, 0.70, 1.20, target=0.585)

    # 板底积水污渍：每块板下沿加深
    for py in range(n):
        ys = py * P + int(P * 0.82)
        ramp = np.linspace(0.0, 1.0, P - int(P * 0.82))[:, None]
        ys_end = min(H, py * P + P)
        seg = alb[ys:ys_end, :]
        seg *= (1.0 - 0.18 * ramp[..., None])

    # 细砂眼：单个像素级气孔，稀疏且不成片（成片会看起来像喷砂涂料）
    pore = rng.random((H, W)) < 0.010
    alb[pore] *= 0.72
    # 大颗粒骨料：极少量亮点，让灰面不是一张纯色纸
    agg = rng.random((H, W)) < 0.004
    alb[agg] *= 1.14

    return alb, blur(height, 1.2)


# ---------- 3. 立缝金属屋面 ----------

def make_roof(rng):
    pitch = 128                 # 立缝间距
    base = np.array([0.44, 0.45, 0.45], np.float32)   # 中位明度约 112-120
    brushed = fbm(W, H, rng, 6, 10)
    alb = base * (0.90 + 0.20 * brushed)[..., None]
    height = np.full((H, W), 0.6, np.float32)

    # 立缝：左侧高光 + 右侧阴影 + 缝顶亮线，读起来是"金属折边"
    for x in range(0, W, pitch):
        alb[:, x:x + 3] *= 0.40                       # 折边阴影
        height[:, x:x + 3] = 1.0
        if x + 5 < W:
            alb[:, x + 4:x + 6] *= 1.36                # 迎光高光条
        if x + 8 < W:
            alb[:, x + 7:x + 9] *= 0.92

    # 板面锈迹：成片、沿缝向下流淌
    rust_n = fbm(W, H, rng, 4, 4)
    rust_grain = fbm(W, H, rng, 5, 48)
    rust = np.clip((rust_n - 0.62) / 0.38, 0, 1) * (0.45 + 0.55 * rust_grain)
    rust = np.clip(rust, 0, 1)
    rust_col = np.array([0.34, 0.19, 0.11], np.float32)
    alb = alb * (1 - rust[..., None] * 0.85) + rust_col * rust[..., None] * 0.85

    # 雨水冲刷的纵向浅色痕
    for _ in range(30):
        sx = int(rng.integers(0, W))
        sw = int(rng.integers(8, 40))
        x0, x1 = max(0, sx - sw // 2), min(W, sx + sw // 2)
        if x1 - x0 < 2:
            continue
        horiz = np.hanning(x1 - x0)[None, :]
        alb[:, x0:x1] *= (1.0 + 0.10 * horiz[..., None])

    # 大尺度风化：屋面长期日晒雨淋的深浅分区
    alb = weather(alb, rng, 0.66, 1.26, target=0.335)
    return alb, blur(height, 1.0)


# ---------- 4. 底商金属门面 ----------

def make_shopfront(rng):
    pitch = 128
    base = np.array([0.30, 0.305, 0.315], np.float32)
    streak = fbm(W, H, rng, 6, 12)
    alb = base * (0.78 + 0.38 * streak)[..., None]
    height = np.full((H, W), 1.0, np.float32)

    # 竖向板缝 + 每块板轻微色差
    for x in range(0, W, pitch):
        alb[:, x:x + 2] *= 0.38
        height[:, x:x + 2] = 0.0
        if x + 3 < W:
            alb[:, x + 3] *= 1.30          # 折边高光
    for i, x in enumerate(range(0, W, pitch)):
        tint = 1.0 + rng.uniform(-0.12, 0.12)
        alb[:, x:x + pitch] *= tint

    # 底部积灰/泥渍
    ramp = np.linspace(0.0, 1.0, 140)[None, :].T
    alb[H - 140:, :] *= (1.0 - 0.42 * ramp[..., None])

    # 零星锈点与磕碰
    rust_n = fbm(W, H, rng, 3, 6)
    rust = np.clip((rust_n - 0.80) / 0.20, 0, 1)
    alb = alb * (1 - rust[..., None] * 0.7) + np.array([0.36, 0.20, 0.12], np.float32) * rust[..., None] * 0.7
    # 大尺度风化：门面整体脏污分区
    alb = weather(alb, rng, 0.70, 1.24, target=0.305)
    return alb, blur(height, 1.0)


# ---------- 5/6. 窗玻璃（含幕墙） ----------

def _glass_panes(rng, cols, rows, frame, name, curtain=False):
    """通用玻璃格子生成：框料(浅灰铝) + 框内凹阴影 + 每格独立色差 + 沿框污渍"""
    alb = np.zeros((H, W, 3), np.float32)
    height = np.ones((H, W), np.float32)

    # 框料：浅灰铝，带轻微拉丝（不要做成近黑）
    alu = np.array([0.615, 0.620, 0.615], np.float32)
    # 框料：铝合金本色 + 极细竖向拉丝，不能做成脏混凝土
    brush = fbm(W, H, rng, 4, 64)
    frame_alb = alu * (0.965 + 0.07 * brush)[..., None]
    alb[:] = frame_alb
    height[:] = 1.0

    pw, ph = W / cols, H / rows
    for r in range(rows):
        for c in range(cols):
            x0 = int(c * pw) + frame
            x1 = int((c + 1) * pw) - frame
            y0 = int(r * ph) + frame
            y1 = int((r + 1) * ph) - frame
            if x1 - x0 < 8 or y1 - y0 < 8:
                continue
            # 玻璃底色：顶亮底暗的竖向渐变（天空反射的近似）
            top, bot = rng.uniform(0.36, 0.44), rng.uniform(0.20, 0.26)
            grad = np.linspace(top, bot, y1 - y0)[:, None]
            tint = np.array([0.92, 1.0, 1.06], np.float32) * (1.0 + rng.uniform(-0.03, 0.03))
            glass = grad[..., None] * tint[None, None, :]
            glass = np.repeat(glass, x1 - x0, axis=1)
            # 玻璃面的云雾/脏感（低频）
            cloud = fbm(x1 - x0, y1 - y0, rng, 4, 3)
            glass *= (0.92 + 0.16 * cloud)[..., None]
            # 斜向淡反射带：一条就够，别做成镜面
            band = (((np.arange(y1 - y0)[:, None] * 0.9 + np.arange(x1 - x0)[None, :]) % 460) < 58).astype(np.float32)
            band = blur(band, 12)   # 羽化成柔和反光带
            glass += 0.020 * band[..., None]
            alb[y0:y1, x0:x1] = glass
            # 玻璃比框低，形成框内凹槽阴影
            height[y0:y1, x0:x1] = 0.35
            # 框内侧 3px 阴影（这一步决定"窗有没有厚度"）
            alb[y0:y0 + 3, x0:x1] *= 0.62
            alb[y1 - 3:y1, x0:x1] *= 0.72
            alb[y0:y1, x0:x0 + 3] *= 0.66
            alb[y0:y1, x1 - 3:x1] *= 0.66
            # 沿框污渍：竖向羽化条纹，从上往下渐隐
            for _ in range(5):
                sw = int(rng.integers(4, 16))
                sx = int(rng.integers(x0 + 4, max(x0 + 5, x1 - sw - 4)))
                sl = int(rng.integers(int((y1 - y0) * 0.25), y1 - y0))
                ramp = np.linspace(0.85, 0.0, sl)[:, None]
                horiz = np.hanning(sw)[None, :]
                a = ramp * horiz * rng.uniform(0.18, 0.40)
                patch = alb[y0:y0 + sl, sx:sx + sw]
                patch *= (1.0 - a[..., None] * 0.30)

    if curtain:
        # 幕墙：加强竖梃（每格加一道中挺），并把框做窄一点更接近幕墙比例
        for c in range(cols):
            x = int(c * pw) + frame // 2
            alb[:, max(0, x - 2):x + 2] = frame_alb[0, 0] * 1.05
            height[:, max(0, x - 2):x + 2] = 1.0

    save(name, alb, height, 1.6)
    return alb


def main():
    rng = np.random.default_rng(20261218)
    results = {}

    a, h = make_brick(rng); save("brick", a, h, 2.4); results["brick"] = a
    a, h = make_facade(rng); save("facade_concrete", a, h, 2.0); results["facade_concrete"] = a
    a, h = make_roof(rng); save("roof", a, h, 2.2); results["roof"] = a
    a, h = make_shopfront(rng); save("shopfront", a, h, 2.0); results["shopfront"] = a
    results["window_glass"] = _glass_panes(rng, 3, 2, 24, "window_glass")
    results["curtain_glass"] = _glass_panes(rng, 4, 4, 18, "curtain_glass", curtain=True)

    # 判据表：跨度/中位/均值，直接打印，便于贴进 manifest
    print(f"{'材质':<18}{'均值':>7}{'P5':>6}{'P50':>6}{'P95':>6}{'跨度':>7}")
    for k, v in results.items():
        s = stats(v)
        print(f"{k:<18}{s['mean']:>7.1f}{s['p5']:>6.0f}{s['p50']:>6.0f}{s['p95']:>6.0f}{s['span']:>7.0f}")


if __name__ == "__main__":
    main()








