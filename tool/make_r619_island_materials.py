# -*- coding: utf-8 -*-
"""
R619-M8 海岛类 M-P1 材质生成器（灯塔 / 海岸地形 / 码头木 / 海面）
================================================================================
用途：
  1. 程序化生成 1024×1024 可无缝平铺的海岛反照率与法线（BGR888 VTF，带完整 mip 链）；
  2. 覆盖 R617 材质升级清单：灯塔（白漆/红漆/灯室玻璃/金属栏杆）、海岸地形
     （草/深草/苔藓/火山土/岩石/海崖/湿沙）、码头木桩与海面；
  3. 生成配套 VMT 文本（仓库只收 VMT，不收 VTF）并部署 VTF/VMT 到游戏 loose，
     供 coord2map 海岛三关编译与实拍使用；
  4. 生成材质总览拼板、2×2 平铺检查图与统计 JSON（材质种数/均色/亮度分位等）。

约定：
  - 固定随机种子与尺寸，重复运行结果确定；
  - 纹理采用周期化频谱噪声 + 环绕绘制，保证 2×2 平铺不出现显式接缝；
  - 法线为切线空间 DirectX 口径（G 向下），与 R565/R618 管线一致；
  - 需要 Python 包：numpy、Pillow、srctools。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from srctools.vtf import VTF, VTFFlags, ImageFormats

# ---------------------------------------------------------------------------
# 路径与全局常量
# ---------------------------------------------------------------------------
REPO = Path(__file__).resolve().parent.parent
REPO_MAT = REPO / "materials" / "coord2map"
STAGE_DEFAULT = Path(r"D:\L4D2_Work\_r619_island_mat")
PREVIEW_DEFAULT = STAGE_DEFAULT / "preview"
GAME_DEFAULT = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
TAU = 2.0 * math.pi
SIZE = 1024


# ---------------------------------------------------------------------------
# 基础工具：周期噪声、模糊、配色、法线与环绕绘制
# ---------------------------------------------------------------------------
def smoothstep(e0: float, e1: float, x: np.ndarray) -> np.ndarray:
    """平滑阶跃：返回 0..1 的平滑权重，避免硬边阈值产生贴纸感。"""
    t = np.clip((x - e0) / (e1 - e0 + 1e-6), 0.0, 1.0)
    return (t * t * (3.0 - 2.0 * t)).astype(np.float32)


def spectral_noise(
    beta: float,
    seed: int,
    aniso: tuple[float, float] = (1.0, 1.0),
    lowcut: float = 1.0,
    highcut: float | None = None,
    angle: float = 0.0,
) -> np.ndarray:
    """
    周期化分形噪声：在频域按 1/f^beta 赋能量后逆 FFT，天然左右/上下无缝。
    aniso=(x 权重, y 权重)：权重越大，该方向越平滑（用于木纹/竖向雨痕）；
    angle 为频谱各向异性的旋转角（弧度，用于斜向浪脊/岩层走向）。
    """
    rng = np.random.default_rng(seed)
    fy = np.fft.fftfreq(SIZE)[:, None] * SIZE
    fx = np.fft.fftfreq(SIZE)[None, :] * SIZE
    if angle != 0.0:
        ca, sa = math.cos(angle), math.sin(angle)
        fx, fy = fx * ca + fy * sa, -fx * sa + fy * ca
    f = np.hypot(fx * float(aniso[0]), fy * float(aniso[1]))
    f[0, 0] = 0.001
    amp = np.zeros_like(f)
    mask = f >= float(lowcut)
    if highcut is not None:
        mask &= f <= float(highcut)
    amp[mask] = f[mask] ** (-float(beta))
    z = rng.normal(size=(SIZE, SIZE)) + 1j * rng.normal(size=(SIZE, SIZE))
    field = np.fft.ifft2(z * amp).real
    lo, hi = np.percentile(field, [0.5, 99.5])
    return np.clip((field - lo) / (hi - lo + 1e-6), 0.0, 1.0).astype(np.float32)


def blur_wrap(a: np.ndarray, sigma: float) -> np.ndarray:
    """周期性高斯模糊（FFT 实现）：处理平铺纹理时不会在边界被拉黑。"""
    if sigma <= 0:
        return a.astype(np.float32)
    fy = np.fft.fftfreq(SIZE)[:, None]
    fx = np.fft.fftfreq(SIZE)[None, :]
    g = np.exp(-2.0 * (np.pi * sigma) ** 2 * (fx * fx + fy * fy))
    return np.fft.ifft2(np.fft.fft2(a) * g).real.astype(np.float32)


def ramp(value: np.ndarray, stops: list[tuple[float, tuple[float, float, float]]]) -> np.ndarray:
    """按 0..1 数值在多段色带间线性插值，得到连续变化的 RGB 反照率。"""
    out = np.zeros((SIZE, SIZE, 3), np.float32)
    xs = [s[0] for s in stops]
    for c in range(3):
        ys = [s[1][c] for s in stops]
        out[..., c] = np.interp(value, xs, ys)
    return out


def mix_c(img: np.ndarray, color: tuple[float, float, float], mask: np.ndarray) -> np.ndarray:
    """把纯色按 mask 比例混入图像，用于苔斑/湿痕/锈迹等局部覆盖。"""
    m = np.clip(mask, 0.0, 1.0)[..., None]
    col = np.array(color, np.float32)[None, None, :]
    return img * (1.0 - m) + col * m


def multiply(img: np.ndarray, factor: np.ndarray) -> np.ndarray:
    """逐通道乘亮度场，并裁到 0..1，避免中途数值溢出。"""
    return np.clip(img * factor[..., None], 0.0, 1.0)


def normal_from_height(height: np.ndarray, strength: float) -> Image.Image:
    """由周期高度场生成切线空间法线（DirectX：G 向下，与 R565/R618 一致）。"""
    gx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5
    gy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5
    nx = -gx * float(strength)
    ny = gy * float(strength)
    nz = np.ones_like(nx)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    nx, ny, nz = nx / ln, ny / ln, nz / ln
    rgb = np.stack((nx * 0.5 + 0.5, ny * 0.5 + 0.5, nz * 0.5 + 0.5), axis=-1)
    return Image.fromarray(np.clip(rgb * 255.0, 0, 255).astype(np.uint8), "RGB")


def to_img(arr: np.ndarray) -> Image.Image:
    """float RGB(0..1) → PIL RGB 图像。"""
    return Image.fromarray(np.clip(arr * 255.0, 0, 255).astype(np.uint8), "RGB")


def alpha_over(base: np.ndarray, overlay: Image.Image) -> np.ndarray:
    """把 RGBA 绘制层叠回 float 反照率底图。"""
    b = to_img(base).convert("RGBA")
    return np.asarray(Image.alpha_composite(b, overlay).convert("RGB"), np.float32) / 255.0


def norm_paint(fill):
    """把 0..1 浮点 RGBA/RGB 或灰度值统一转成 PIL 需要的 0..255 整数。"""
    if isinstance(fill, (tuple, list)):
        vals = list(fill)
        if len(vals) >= 3 and any(isinstance(v, float) and v <= 1.0 for v in vals[:3]):
            rgb = [int(round(max(0.0, min(1.0, float(v))) * 255.0)) for v in vals[:3]]
            if len(vals) >= 4:
                rgb.append(int(round(float(vals[3]))))
            return tuple(rgb)
        return tuple(int(round(float(v))) for v in vals)
    if isinstance(fill, float):
        return int(round(fill))
    return fill


def wrap_offsets(minx: float, maxx: float, miny: float, maxy: float, margin: float = 6.0) -> list[tuple[int, int]]:
    """计算环绕绘制的平移副本：只有贴近边缘的图元才多画一份到对边。"""
    xs = [0]
    ys = [0]
    if minx < margin:
        xs.append(SIZE)
    if maxx > SIZE - margin:
        xs.append(-SIZE)
    if miny < margin:
        ys.append(SIZE)
    if maxy > SIZE - margin:
        ys.append(-SIZE)
    return [(dx, dy) for dx in xs for dy in ys]


def line_wrap(draw: ImageDraw.ImageDraw, pts: list[tuple[float, float]], fill, width: int = 1) -> None:
    """跨边界折线：在需要时把同一折线平移到对边再画一次，保证无缝。"""
    fill = norm_paint(fill)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    for dx, dy in wrap_offsets(min(xs), max(xs), min(ys), max(ys), width + 4):
        draw.line([(p[0] + dx, p[1] + dy) for p in pts], fill=fill, width=width, joint="curve")


def ellipse_wrap(draw: ImageDraw.ImageDraw, cx: float, cy: float, rx: float, ry: float, fill, outline=None) -> None:
    """跨边界椭圆/圆点：按需要平移副本到对边，保证无缝。"""
    fill = norm_paint(fill)
    outline = norm_paint(outline) if outline is not None else None
    for dx, dy in wrap_offsets(cx - rx, cx + rx, cy - ry, cy + ry, 4):
        draw.ellipse([cx - rx + dx, cy - ry + dy, cx + rx + dx, cy + ry + dy], fill=fill, outline=outline)


def poly_wrap(draw: ImageDraw.ImageDraw, pts: list[tuple[float, float]], fill) -> None:
    """跨边界多边形：叶子、碎片、石块等用。"""
    fill = norm_paint(fill)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    for dx, dy in wrap_offsets(min(xs), max(xs), min(ys), max(ys), 3):
        draw.polygon([(p[0] + dx, p[1] + dy) for p in pts], fill=fill)


def rot_ellipse_pts(cx: float, cy: float, rx: float, ry: float, ang: float, n: int = 10) -> list[tuple[float, float]]:
    """生成旋转椭圆的多边形顶点，用于叶片/碎石轮廓。"""
    ca, sa = math.cos(ang), math.sin(ang)
    pts = []
    for i in range(n):
        t = (i / n) * math.tau
        x = math.cos(t) * rx
        y = math.sin(t) * ry
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return pts


def fmt_rgb(c: tuple[float, float, float]) -> tuple[int, int, int]:
    """0..1 浮点色 → 0..255 整数色，用于 PIL 绘制。"""
    return tuple(int(max(0, min(255, round(v * 255)))) for v in c)


def jitter_color(rng: np.random.Generator, base: tuple[float, float, float], amt: float = 0.05) -> tuple[float, float, float]:
    """给绘制色加轻微明暗/色偏抖动，避免整片草叶同色。"""
    d = float(rng.normal(0.0, amt))
    return tuple(float(max(0.0, min(1.0, c + d + rng.normal(0.0, amt * 0.25)))) for c in base)


# ---------------------------------------------------------------------------
# 1. 海岸草地（两种：向阳草丛 / 深色蕨苔）
# ---------------------------------------------------------------------------
def make_coast_grass() -> tuple[Image.Image, Image.Image, dict]:
    """海岸向阳草丛【R619-M8b】：低对比橄榄绿底 + 细碎短草，去掉大亮点/白花图章，与深蕨苔同明度带。"""
    rng = np.random.default_rng(61901)
    macro = spectral_noise(2.5, 6101)
    mid = spectral_noise(1.9, 6102)
    grain = spectral_noise(1.0, 6103, lowcut=24)
    patch = smoothstep(0.62, 0.90, spectral_noise(3.1, 6104))
    base = ramp(0.22 * macro + 0.40 * mid + 0.38 * grain, [
        (0.00, (0.055, 0.080, 0.038)),
        (0.30, (0.090, 0.130, 0.052)),
        (0.55, (0.135, 0.185, 0.072)),
        (0.78, (0.190, 0.245, 0.100)),
        (1.00, (0.255, 0.295, 0.135)),
    ])
    # 枯草斑：大幅压低对比，只保留柔和色温变化，避免贴图变成黄绿拼布
    base = mix_c(base, (0.265, 0.255, 0.140), patch * 0.20)
    base = multiply(base, 0.90 + 0.20 * grain) * 1.30

    ov = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    hm = Image.new("L", (SIZE, SIZE), 0)
    dh = ImageDraw.Draw(hm)
    palette = [
        (0.075, 0.110, 0.050), (0.112, 0.158, 0.068), (0.155, 0.210, 0.088),
        (0.200, 0.260, 0.106), (0.238, 0.295, 0.128), (0.285, 0.325, 0.152),
    ]
    # 先铺一层深色短草，构成阴影与厚度；尺度缩小到 4~10px，避免平铺后被读成图章
    for _ in range(4200):
        x = float(rng.uniform(0, SIZE))
        y = float(rng.uniform(0, SIZE))
        ang = float(rng.normal(-0.35, 0.42))
        ln = float(rng.uniform(4, 10))
        dx, dy = math.cos(ang) * ln, math.sin(ang) * ln
        col = jitter_color(rng, palette[int(rng.integers(0, 3))], 0.018)
        pts = [(x, y), (x + dx * 0.55 + rng.normal(0, 0.7), y + dy * 0.55), (x + dx, y + dy + rng.normal(0, 0.6))]
        line_wrap(dr, pts, fmt_rgb(col) + (int(rng.integers(95, 140)),), 1)
        line_wrap(dh, pts, int(rng.integers(100, 160)), 1)
    # 再铺向阳草叶：短而细（5~15px），只留低对比明暗变化，不再用高亮长叶抢占视觉
    for _ in range(5600):
        x = float(rng.uniform(0, SIZE))
        y = float(rng.uniform(0, SIZE))
        ang = float(rng.normal(-0.42, 0.58))
        ln = float(rng.uniform(5, 15))
        bend = float(rng.normal(0.0, 1.4))
        dx, dy = math.cos(ang) * ln, math.sin(ang) * ln
        col = jitter_color(rng, palette[int(rng.integers(1, 6))], 0.022)
        pts = [
            (x, y),
            (x + dx * 0.36 + bend, y + dy * 0.36 - abs(bend) * 0.2),
            (x + dx * 0.72 - bend * 0.5, y + dy * 0.72),
            (x + dx, y + dy),
        ]
        line_wrap(dr, pts, fmt_rgb(col) + (int(rng.integers(110, 165)),), 2 if rng.random() < 0.18 else 1)
        line_wrap(dh, pts, int(rng.integers(130, 200)), 1)
    # 极少量细碎草籽/枯斑：1px 级、低对比、数量收敛，彻底消除“白点平铺”感
    for _ in range(140):
        cx, cy = float(rng.uniform(0, SIZE)), float(rng.uniform(0, SIZE))
        col = (0.235, 0.250, 0.150, 150) if rng.random() < 0.75 else (0.285, 0.255, 0.145, 140)
        r = float(rng.uniform(0.7, 1.3))
        ellipse_wrap(dr, cx, cy, r, r * float(rng.uniform(0.7, 1.1)), col)
        ellipse_wrap(dh, cx, cy, 1.2, 1.2, 170)

    img = alpha_over(base, ov)
    h = 0.42 * blur_wrap(np.asarray(hm, np.float32) / 255.0, 0.55) + 0.32 * mid + 0.26 * grain
    h += 0.14 * macro
    normal = normal_from_height(h, 3.0)
    return to_img(img), normal, {"family": "terrain", "note": "R619-M8b 海岸向阳草丛：同明度带低对比细草，无白花图章"}


def make_coast_grass_b() -> tuple[Image.Image, Image.Image, dict]:
    """深色蕨苔【R619-M8b】：抬亮到与向阳草同明度带，蕨叶缩到 5~11px 低对比细纹，不再出现大叶片图章。"""
    rng = np.random.default_rng(61902)
    macro = spectral_noise(2.7, 6201)
    mid = spectral_noise(2.0, 6202)
    grain = spectral_noise(1.1, 6203, lowcut=22)
    soil = smoothstep(0.58, 0.90, spectral_noise(2.8, 6204))
    base = ramp(0.46 * macro + 0.36 * mid + 0.18 * grain, [
        (0.00, (0.048, 0.080, 0.045)),
        (0.34, (0.072, 0.118, 0.060)),
        (0.60, (0.102, 0.160, 0.078)),
        (0.82, (0.138, 0.205, 0.098)),
        (1.00, (0.180, 0.250, 0.120)),
    ])
    base = mix_c(base, (0.150, 0.135, 0.088), soil * 0.24)
    base = multiply(base, 0.90 + 0.20 * grain) * 1.58

    ov = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    hm = Image.new("L", (SIZE, SIZE), 0)
    dh = ImageDraw.Draw(hm)
    # 底层细茎/暗叶：缩到 4~11px、低透明度
    for _ in range(2400):
        x, y = float(rng.uniform(0, SIZE)), float(rng.uniform(0, SIZE))
        ang = float(rng.uniform(-math.pi, math.pi))
        ln = float(rng.uniform(4, 11))
        col = jitter_color(rng, (0.098, 0.150, 0.082), 0.016)
        pts = [(x, y), (x + math.cos(ang) * ln, y + math.sin(ang) * ln)]
        line_wrap(dr, pts, fmt_rgb(col) + (85,), 1)
        line_wrap(dh, pts, 130, 1)
    # 阔叶蕨：改成小而密的低对比细叶（rx 4.5~10.5 / ry 1.4~3.0），删掉大阴影块
    leaf_cols = [(0.115, 0.180, 0.098), (0.140, 0.212, 0.112), (0.165, 0.245, 0.128), (0.192, 0.278, 0.145)]
    for _ in range(1900):
        cx, cy = float(rng.uniform(0, SIZE)), float(rng.uniform(0, SIZE))
        ang = float(rng.normal(-0.45, 0.9))
        rx = float(rng.uniform(4.5, 10.5))
        ry = float(rng.uniform(1.4, 3.0))
        # 暗影：只偏移 0.6px、低透明度，避免形成贴纸描边
        poly_wrap(dr, [(x + 0.6, y + 0.8) for x, y in rot_ellipse_pts(cx, cy, rx, ry, ang, 8)], (12, 24, 14, 70))
        col = jitter_color(rng, leaf_cols[int(rng.integers(0, len(leaf_cols)))], 0.016)
        poly_wrap(dr, rot_ellipse_pts(cx, cy, rx, ry, ang, 10), fmt_rgb(col) + (int(rng.integers(110, 155)),))
        # 主脉压到极细低对比
        mx, my = cx + math.cos(ang) * rx * 0.8, cy + math.sin(ang) * rx * 0.8
        line_wrap(dr, [(cx - math.cos(ang) * rx * 0.75, cy - math.sin(ang) * rx * 0.75), (mx, my)],
                  (int(col[0] * 255 * 1.16), int(col[1] * 255 * 1.14), int(col[2] * 255 * 1.10), 105), 1)
        poly_wrap(dh, rot_ellipse_pts(cx, cy, rx, ry, ang, 8), int(rng.integers(130, 190)))
    # 落叶层：细短赭叶，数量减半、更小更淡，避免褐色条状图章
    litter = [(0.215, 0.186, 0.116), (0.248, 0.208, 0.126), (0.190, 0.168, 0.110), (0.270, 0.224, 0.136)]
    for _ in range(420):
        cx, cy = float(rng.uniform(0, SIZE)), float(rng.uniform(0, SIZE))
        ang = float(rng.uniform(-math.pi, math.pi))
        rx, ry = float(rng.uniform(3, 8)), float(rng.uniform(1.0, 2.2))
        col = jitter_color(rng, litter[int(rng.integers(0, 4))], 0.014)
        poly_wrap(dr, rot_ellipse_pts(cx, cy, rx, ry, ang, 8), fmt_rgb(col) + (int(rng.integers(95, 140)),))
        poly_wrap(dh, rot_ellipse_pts(cx, cy, rx, ry, ang, 8), 120)

    img = alpha_over(base, ov)
    h = 0.45 * blur_wrap(np.asarray(hm, np.float32) / 255.0, 0.65) + 0.32 * mid + 0.23 * grain
    normal = normal_from_height(h, 3.4)
    return to_img(img), normal, {"family": "terrain", "note": "R619-M8b 深色蕨苔：同明度带低对比细蕨叶，无大叶图章"}


def make_coast_moss() -> tuple[Image.Image, Image.Image, dict]:
    """湿苔藓地【R619-M8b】：提亮并收紧与草地明度差，苔垫缩小到 1.6~4.2px、低对比，湿石缩为少量细碎灰绿点。"""
    rng = np.random.default_rng(61903)
    macro = spectral_noise(2.7, 6301)
    clump = spectral_noise(2.1, 6302, lowcut=3)
    fine = spectral_noise(1.6, 6303, lowcut=14)
    grain = spectral_noise(1.0, 6304, lowcut=28)
    wet = smoothstep(0.62, 0.92, spectral_noise(3.0, 6305))
    base = ramp(0.44 * macro + 0.38 * clump + 0.18 * fine, [
        (0.00, (0.060, 0.088, 0.045)),
        (0.30, (0.088, 0.128, 0.058)),
        (0.55, (0.118, 0.168, 0.070)),
        (0.78, (0.152, 0.208, 0.086)),
        (1.00, (0.192, 0.252, 0.112)),
    ])
    base = mix_c(base, (0.060, 0.078, 0.052), wet * 0.26)
    base = multiply(base, 0.88 + 0.24 * grain) * 1.56
    ov = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    hm = Image.new("L", (SIZE, SIZE), 0)
    dh = ImageDraw.Draw(hm)
    # 苔垫小团：缩到 1.6~4.2px，降低亮顶/暗根对比，平铺后不再呈颗粒图章
    for _ in range(3200):
        cx, cy = float(rng.uniform(0, SIZE)), float(rng.uniform(0, SIZE))
        r = float(rng.uniform(1.6, 4.2))
        t = int(rng.integers(0, 3))
        col = [(0.132, 0.188, 0.078), (0.160, 0.224, 0.090), (0.194, 0.260, 0.104)][t]
        col = jitter_color(rng, col, 0.014)
        ellipse_wrap(dr, cx + r * 0.16, cy + r * 0.20, r, r * 0.72, (26, 38, 22, 80))
        ellipse_wrap(dr, cx, cy, r, r * 0.68, fmt_rgb(col) + (120,))
        ellipse_wrap(dr, cx - r * 0.22, cy - r * 0.22, r * 0.34, r * 0.22,
                     (min(255, int(col[0] * 255 * 1.16)), min(255, int(col[1] * 255 * 1.15)), int(col[2] * 255 * 1.10), 90))
        ellipse_wrap(dh, cx, cy, r, r * 0.72, int(rng.integers(130, 190)))
    # 零星湿石：数量 85→26，尺寸 2~6px，灰绿色低对比，去掉白色鹅卵石感
    for _ in range(26):
        cx, cy = float(rng.uniform(0, SIZE)), float(rng.uniform(0, SIZE))
        rx, ry = float(rng.uniform(2.0, 5.5)), float(rng.uniform(1.5, 4.0))
        ang = float(rng.uniform(-math.pi, math.pi))
        g = float(rng.uniform(0.32, 0.46))
        col = (g * 0.98, g * 1.02, g * 0.88, 195)
        poly_wrap(dr, rot_ellipse_pts(cx + 0.7, cy + 0.9, rx, ry, ang, 8), (16, 24, 16, 110))
        poly_wrap(dr, rot_ellipse_pts(cx, cy, rx, ry, ang, 10), fmt_rgb(col[:3]) + (col[3],))
        poly_wrap(dr, rot_ellipse_pts(cx - rx * 0.14, cy - ry * 0.20, rx * 0.42, ry * 0.32, ang, 8),
                  (min(255, int(g * 288)), min(255, int(g * 290)), int(g * 264), 95))
        poly_wrap(dh, rot_ellipse_pts(cx, cy, rx, ry, ang, 10), 200)
    img = alpha_over(base, ov)
    h = 0.42 * clump + 0.42 * blur_wrap(np.asarray(hm, np.float32) / 255.0, 0.65) + 0.16 * grain
    normal = normal_from_height(h, 3.6)
    return to_img(img), normal, {"family": "terrain", "note": "R619-M8b 湿苔藓：同明度带低对比细苔垫，小湿石收敛"}


# ---------------------------------------------------------------------------
# 2. 火山土 / 岩石 / 海崖 / 湿沙
# ---------------------------------------------------------------------------
def make_coast_dirt() -> tuple[Image.Image, Image.Image, dict]:
    """火山灰土：深褐-灰黑壤土，密布玄武岩碎砾与浅色浮石粒，适合林下小径。"""
    rng = np.random.default_rng(61904)
    macro = spectral_noise(2.6, 6401)
    mid = spectral_noise(1.9, 6402)
    grain = spectral_noise(0.9, 6403, lowcut=26)
    damp = smoothstep(0.56, 0.88, spectral_noise(2.8, 6404))
    base = ramp(0.48 * macro + 0.34 * mid + 0.18 * grain, [
        (0.00, (0.070, 0.060, 0.050)),
        (0.30, (0.145, 0.122, 0.100)),
        (0.58, (0.230, 0.195, 0.155)),
        (0.82, (0.320, 0.275, 0.220)),
        (1.00, (0.430, 0.375, 0.300)),
    ])
    base = mix_c(base, (0.070, 0.066, 0.060), damp * 0.42)
    base = multiply(base, 0.84 + 0.32 * grain)

    ov = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    hm = Image.new("L", (SIZE, SIZE), 0)
    dh = ImageDraw.Draw(hm)
    # 细砂砾：大量 1-3px 颗粒，颜色覆盖黑/灰/棕/浅浮石
    grit = [(0.08, 0.08, 0.08), (0.18, 0.16, 0.14), (0.30, 0.26, 0.21), (0.42, 0.36, 0.28), (0.55, 0.50, 0.42)]
    for _ in range(3100):
        cx, cy = float(rng.uniform(0, SIZE)), float(rng.uniform(0, SIZE))
        r = float(rng.uniform(0.7, 2.4))
        col = jitter_color(rng, grit[int(rng.integers(0, len(grit)))], 0.035)
        ellipse_wrap(dr, cx, cy, r, r * float(rng.uniform(0.65, 1.0)), fmt_rgb(col) + (int(rng.integers(130, 200)),))
        ellipse_wrap(dh, cx, cy, r, r, 190)
    # 较大碎石：带偏移阴影与顶面高光（数量收敛，避免“巧克力豆”式均匀铺点）
    for _ in range(150):
        cx, cy = float(rng.uniform(0, SIZE)), float(rng.uniform(0, SIZE))
        rx = float(rng.uniform(3.5, 12))
        ry = rx * float(rng.uniform(0.55, 0.9))
        ang = float(rng.uniform(-math.pi, math.pi))
        g = float(rng.uniform(0.20, 0.42))
        col = (g * 1.03, g * 0.98, g * 0.90)
        poly_wrap(dr, rot_ellipse_pts(cx + 2.2, cy + 2.8, rx, ry, ang, 9), (10, 8, 7, 170))
        poly_wrap(dr, rot_ellipse_pts(cx, cy, rx, ry, ang, 10), fmt_rgb(col) + (240,))
        poly_wrap(dr, rot_ellipse_pts(cx - rx * 0.16, cy - ry * 0.24, rx * 0.55, ry * 0.45, ang, 8), (min(255, int(col[0] * 285)), min(255, int(col[1] * 280)), min(255, int(col[2] * 270)), 150))
        poly_wrap(dh, rot_ellipse_pts(cx, cy, rx, ry, ang, 10), 245)
    # 少量枯叶/草根
    for _ in range(180):
        cx, cy = float(rng.uniform(0, SIZE)), float(rng.uniform(0, SIZE))
        ang = float(rng.uniform(-math.pi, math.pi))
        ln = float(rng.uniform(8, 24))
        line_wrap(dr, [(cx, cy), (cx + math.cos(ang) * ln, cy + math.sin(ang) * ln)], (92, 78, 45, 170), 1)
    img = alpha_over(base, ov)
    h = 0.50 * blur_wrap(np.asarray(hm, np.float32) / 255.0, 0.55) + 0.30 * mid + 0.20 * grain
    normal = normal_from_height(h, 4.4)
    return to_img(img), normal, {"family": "terrain", "note": "火山灰土：深褐壤土+玄武岩砾+浮石粒"}


def make_coast_rock() -> tuple[Image.Image, Image.Image, dict]:
    """风化火山岩：灰蓝/灰褐岩面、节理与裂隙、地衣斑与矿物颗粒。"""
    rng = np.random.default_rng(61905)
    macro = spectral_noise(2.6, 6501)
    plate = spectral_noise(2.2, 6502, lowcut=2)
    mid = spectral_noise(1.7, 6503)
    grain = spectral_noise(0.9, 6504, lowcut=26)
    base = ramp(0.44 * macro + 0.34 * plate + 0.14 * mid + 0.08 * grain, [
        (0.00, (0.125, 0.135, 0.138)),
        (0.28, (0.230, 0.240, 0.238)),
        (0.52, (0.345, 0.350, 0.335)),
        (0.74, (0.455, 0.440, 0.405)),
        (1.00, (0.575, 0.535, 0.475)),
    ])
    # 氧化铁/海盐色斑
    rust = smoothstep(0.62, 0.90, spectral_noise(2.7, 6505))
    base = mix_c(base, (0.42, 0.30, 0.20), rust * 0.34)
    salt = smoothstep(0.72, 0.95, spectral_noise(2.1, 6506, lowcut=4))
    base = mix_c(base, (0.66, 0.65, 0.58), salt * 0.28)
    base = multiply(base, 0.82 + 0.36 * grain)

    ov = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    hm = Image.new("L", (SIZE, SIZE), 0)
    dh = ImageDraw.Draw(hm)
    # 地衣：浅灰绿/赭色不规则圆斑，半透明、不抢岩石主色
    for _ in range(260):
        cx, cy = float(rng.uniform(0, SIZE)), float(rng.uniform(0, SIZE))
        r = float(rng.uniform(4, 18))
        col = (0.50, 0.55, 0.34, 70) if rng.random() < 0.65 else (0.60, 0.48, 0.25, 60)
        for k in range(4):
            ox, oy = rng.normal(0, r * 0.35, 2)
            ellipse_wrap(dr, cx + ox, cy + oy, r * float(rng.uniform(0.45, 0.9)), r * float(rng.uniform(0.35, 0.75)), col)
        ellipse_wrap(dh, cx, cy, r * 0.7, r * 0.5, 110)
    # 主裂隙：折线 + 一侧受光唇线
    cracks = []
    for _ in range(26):
        x, y = float(rng.uniform(0, SIZE)), float(rng.uniform(0, SIZE))
        pts = [(x, y)]
        ang = float(rng.uniform(-math.pi, math.pi))
        for _s in range(int(rng.integers(5, 12))):
            ang += float(rng.normal(0, 0.38))
            step = float(rng.uniform(22, 58))
            x += math.cos(ang) * step
            y += math.sin(ang) * step
            pts.append((x, y))
        cracks.append(pts)
        line_wrap(dr, [(p[0] + 1.6, p[1] + 1.8) for p in pts], (0.72, 0.70, 0.62, 75), 1)
        line_wrap(dr, pts, (0.065, 0.070, 0.068, 210), int(rng.integers(1, 3)))
        line_wrap(dh, pts, 25, 3)
    # 细裂隙
    for _ in range(130):
        x, y = float(rng.uniform(0, SIZE)), float(rng.uniform(0, SIZE))
        ang = float(rng.uniform(-math.pi, math.pi))
        pts = [(x, y)]
        for _s in range(int(rng.integers(2, 5))):
            ang += float(rng.normal(0, 0.55))
            step = float(rng.uniform(8, 28))
            x += math.cos(ang) * step
            y += math.sin(ang) * step
            pts.append((x, y))
        line_wrap(dr, pts, (0.10, 0.105, 0.10, 150), 1)
        line_wrap(dh, pts, 60, 1)
    img = alpha_over(base, ov)
    # 高度场：低频岩板起伏 + 中频碎裂 + 裂隙负值 + 细颗粒
    h = 0.42 * blur_wrap(plate, 3.0) + 0.24 * blur_wrap(hm, 0.7) / 255.0 + 0.22 * mid + 0.12 * grain
    normal = normal_from_height(h, 6.0)
    return to_img(img), normal, {"family": "terrain", "note": "风化火山岩：节理+裂隙+地衣+盐斑"}


def make_coast_cliff() -> tuple[Image.Image, Image.Image, dict]:
    """海蚀崖壁：横向层理/竖向裂隙/潮湿水痕/盐析与藻斑，用于陡坡和 WVT 第二层。"""
    rng = np.random.default_rng(61906)
    xg = np.arange(SIZE, dtype=np.float32)[None, :] / SIZE
    yg = np.arange(SIZE, dtype=np.float32)[:, None] / SIZE
    warp = spectral_noise(2.6, 6601)
    mid = spectral_noise(1.7, 6602)
    grain = spectral_noise(0.9, 6603, lowcut=24)
    warp2 = spectral_noise(2.4, 6607)
    # 块状断层：横向分 5 个岩块，每块给层理不同竖向错位，打断规则正弦波纹
    blk_f = xg * 5.0 + 0.55 * (warp2 - 0.5)
    blk = np.floor(blk_f).astype(np.int32) % 5
    blk_shift = np.array([0.00, 0.15, 0.06, 0.21, 0.11], np.float32)[blk]
    # 9 层沉积层：层号与 y 方向严格周期同步（+9 层刚好回到同一层），保证平铺无缝
    s = yg * 9.0 + 0.90 * (warp - 0.5) + blk_shift
    layer_f = np.floor(s)
    lidx = np.mod(layer_f.astype(np.int32), 9)
    frac = s - layer_f
    edge = np.minimum(frac, 1.0 - frac)
    seam = 1.0 - smoothstep(0.015, 0.075, edge)
    layer_tones = np.array([0.22, 0.66, 0.38, 0.78, 0.46, 0.86, 0.30, 0.58, 0.72], np.float32)
    tone = layer_tones[lidx]
    # 岩面破碎度：把层理色调与中频岩板起伏混合，避免读成整齐砖墙
    plates = spectral_noise(1.9, 6608, lowcut=4)
    bands = np.clip(0.44 * tone + 0.20 * mid + 0.16 * plates + 0.10 * warp + 0.10 * grain - 0.10 * seam, 0.0, 1.0)
    base = ramp(bands, [
        (0.00, (0.070, 0.086, 0.092)),
        (0.24, (0.155, 0.176, 0.178)),
        (0.48, (0.265, 0.278, 0.262)),
        (0.72, (0.390, 0.372, 0.322)),
        (1.00, (0.520, 0.475, 0.390)),
    ])
    # 铁锈层（偏暖的沉积夹层）与潮湿竖向水痕
    rust = smoothstep(0.48, 0.80, spectral_noise(2.3, 6604, lowcut=3)) * smoothstep(0.26, 0.74, tone)
    base = mix_c(base, (0.39, 0.255, 0.155), rust * 0.38)
    streak = spectral_noise(1.7, 6605, aniso=(0.45, 3.4), lowcut=2)
    wet = smoothstep(0.58, 0.88, blur_wrap(streak, 1.2))
    base = multiply(base, 0.62 + 0.38 * (1.0 - 0.55 * wet))
    algae = smoothstep(0.60, 0.88, spectral_noise(2.4, 6606, lowcut=3)) * 0.38
    base = mix_c(base, (0.105, 0.165, 0.085), algae)
    # 层缝压暗，让沉积层边界读得出来但不形成整片黑带
    base = multiply(base, 1.0 - 0.16 * seam)
    base = multiply(base, 0.84 + 0.32 * grain)

    ov = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    hm = Image.new("L", (SIZE, SIZE), 0)
    dh = ImageDraw.Draw(hm)
    # 竖向节理/裂缝：海崖最显眼的构造
    for _ in range(34):
        x, y = float(rng.uniform(0, SIZE)), float(rng.uniform(0, SIZE))
        pts = [(x, y)]
        ang = float(rng.normal(math.pi / 2, 0.28))
        for _s in range(int(rng.integers(5, 12))):
            ang += float(rng.normal(0, 0.26))
            step = float(rng.uniform(30, 86))
            x += math.cos(ang) * step
            y += math.sin(ang) * step
            pts.append((x, y))
        line_wrap(dr, [(p[0] + 1.8, p[1] + 0.8) for p in pts], (0.60, 0.58, 0.50, 65), 1)
        line_wrap(dr, pts, (0.035, 0.045, 0.047, 220), int(rng.integers(1, 4)))
        line_wrap(dh, pts, 22, 4)
    # 盐析白斑
    for _ in range(300):
        cx, cy = float(rng.uniform(0, SIZE)), float(rng.uniform(0, SIZE))
        r = float(rng.uniform(1.0, 4.0))
        ellipse_wrap(dr, cx, cy, r, r * 0.7, (0.72, 0.72, 0.65, 80))
    img = alpha_over(base, ov)
    # 高度：沉积层台阶（缝处凹下）+ 竖向节理 + 岩面起伏
    h = 0.28 * tone - 0.11 * seam + 0.26 * blur_wrap(hm, 0.8) / 255.0 + 0.22 * warp + 0.16 * mid + 0.12 * grain
    normal = normal_from_height(h, 7.5)
    return to_img(img), normal, {"family": "terrain", "note": "海蚀崖：9 层沉积层+块状断层+竖向节理+潮湿水痕"}


def make_coast_sand() -> tuple[Image.Image, Image.Image, dict]:
    """湿海滨砂：灰褐湿沙、波痕、贝壳碎片与黑色火山砂粒。"""
    rng = np.random.default_rng(61907)
    xg = np.arange(SIZE, dtype=np.float32)[None, :] / SIZE
    yg = np.arange(SIZE, dtype=np.float32)[:, None] / SIZE
    macro = spectral_noise(2.7, 6701)
    mid = spectral_noise(2.0, 6702)
    grain = spectral_noise(0.8, 6703, lowcut=30)
    warp = spectral_noise(2.4, 6704)
    warp2 = spectral_noise(2.2, 6706)
    wet = smoothstep(0.52, 0.88, spectral_noise(2.8, 6705))
    # 波痕：8 个主周期 + 强扭曲 + 幅度受低频斑块调制，避免规则“灯芯绒”条纹
    ripple_amp = 0.30 + 0.70 * smoothstep(0.30, 0.78, spectral_noise(2.6, 6708))
    phase = TAU * (yg * 8.0 + 0.55 * np.sin(TAU * xg * 2.0) + 1.05 * (warp - 0.5) + 0.28 * (warp2 - 0.5))
    ripple = 0.5 + 0.5 * ripple_amp * np.sin(phase + 0.45 * np.sin(TAU * xg * 4.0))
    ripple2 = 0.5 + 0.5 * np.sin(phase * 2.0 + 1.4 + 0.6 * (warp - 0.5))
    sandv = 0.47 * macro + 0.26 * mid + 0.12 * ripple + 0.15 * grain
    base = ramp(np.clip(sandv, 0, 1), [
        (0.00, (0.210, 0.195, 0.160)),
        (0.30, (0.350, 0.320, 0.255)),
        (0.55, (0.500, 0.455, 0.360)),
        (0.78, (0.625, 0.570, 0.450)),
        (1.00, (0.725, 0.670, 0.535)),
    ])
    base = mix_c(base, (0.250, 0.235, 0.195), wet * 0.46)
    base = multiply(base, 0.86 + 0.26 * grain)

    ov = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    hm = Image.new("L", (SIZE, SIZE), 0)
    dh = ImageDraw.Draw(hm)
    # 深色火山砂粒 + 浅色石英粒
    for _ in range(5200):
        cx, cy = float(rng.uniform(0, SIZE)), float(rng.uniform(0, SIZE))
        r = float(rng.uniform(0.6, 1.8))
        if rng.random() < 0.55:
            col = (0.085, 0.080, 0.072, int(rng.integers(130, 210)))
        else:
            col = (0.78, 0.74, 0.62, int(rng.integers(100, 175)))
        ellipse_wrap(dr, cx, cy, r, r * float(rng.uniform(0.6, 1.0)), col)
    # 贝壳碎片：浅粉/米白小薄片
    for _ in range(120):
        cx, cy = float(rng.uniform(0, SIZE)), float(rng.uniform(0, SIZE))
        rx, ry = float(rng.uniform(2.0, 5.5)), float(rng.uniform(1.2, 3.0))
        ang = float(rng.uniform(-math.pi, math.pi))
        col = (0.86, 0.81, 0.72, 190) if rng.random() < 0.7 else (0.81, 0.68, 0.62, 180)
        poly_wrap(dr, rot_ellipse_pts(cx + 1.0, cy + 1.2, rx, ry, ang, 7), (0.15, 0.13, 0.11, 95))
        poly_wrap(dr, rot_ellipse_pts(cx, cy, rx, ry, ang, 7), col)
        poly_wrap(dh, rot_ellipse_pts(cx, cy, rx, ry, ang, 7), 205)
    # 小卵石
    for _ in range(70):
        cx, cy = float(rng.uniform(0, SIZE)), float(rng.uniform(0, SIZE))
        rx, ry = float(rng.uniform(3, 9)), float(rng.uniform(2, 6))
        ang = float(rng.uniform(-math.pi, math.pi))
        g = float(rng.uniform(0.18, 0.48))
        poly_wrap(dr, rot_ellipse_pts(cx + 1.5, cy + 1.8, rx, ry, ang, 8), (0.12, 0.11, 0.09, 130))
        poly_wrap(dr, rot_ellipse_pts(cx, cy, rx, ry, ang, 9), (g, g * 0.96, g * 0.88, 230))
        poly_wrap(dh, rot_ellipse_pts(cx, cy, rx, ry, ang, 9), 235)
    img = alpha_over(base, ov)
    h = 0.26 * blur_wrap(ripple, 1.4) + 0.10 * blur_wrap(ripple2, 0.9) + 0.27 * blur_wrap(hm, 0.5) / 255.0 + 0.22 * mid + 0.15 * grain
    normal = normal_from_height(h, 2.7)
    return to_img(img), normal, {"family": "terrain", "note": "湿海滨砂：波痕+贝壳碎片+火山砂粒"}


# ---------------------------------------------------------------------------
# 3. 灯塔（白漆 / 红漆 / 灯室玻璃 / 镀锌金属）
# ---------------------------------------------------------------------------
def make_lighthouse_white() -> tuple[Image.Image, Image.Image, dict]:
    """灯塔白漆：暖白石灰涂层、竖向雨痕/盐雾、细微龟裂与局部剥落。"""
    rng = np.random.default_rng(61908)
    trowel = spectral_noise(2.2, 6801)
    mid = spectral_noise(1.8, 6802)
    grain = spectral_noise(0.9, 6803, lowcut=26)
    base = ramp(0.55 * trowel + 0.30 * mid + 0.15 * grain, [
        (0.00, (0.565, 0.575, 0.535)),
        (0.35, (0.700, 0.705, 0.660)),
        (0.65, (0.800, 0.800, 0.750)),
        (1.00, (0.880, 0.875, 0.815)),
    ])
    # 竖向雨痕：沿海灯塔最常见的盐雾/雨水污迹
    streak = spectral_noise(1.75, 6804, aniso=(0.48, 3.6), lowcut=2)
    wet = smoothstep(0.58, 0.90, blur_wrap(streak, 1.1))
    base = mix_c(base, (0.500, 0.535, 0.495), wet * 0.40)
    # 局部藻绿与盐析白斑
    algae = smoothstep(0.68, 0.92, spectral_noise(2.5, 6805, lowcut=3))
    base = mix_c(base, (0.42, 0.49, 0.34), algae * 0.30)
    salt = smoothstep(0.72, 0.94, spectral_noise(2.1, 6806, lowcut=5))
    base = mix_c(base, (0.90, 0.89, 0.83), salt * 0.35)
    base = multiply(base, 0.94 + 0.12 * grain)

    ov = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    hm = Image.new("L", (SIZE, SIZE), 0)
    dh = ImageDraw.Draw(hm)
    # 细龟裂
    for _ in range(38):
        x, y = float(rng.uniform(0, SIZE)), float(rng.uniform(0, SIZE))
        ang = float(rng.uniform(-math.pi, math.pi))
        pts = [(x, y)]
        for _s in range(int(rng.integers(3, 9))):
            ang += float(rng.normal(0, 0.42))
            step = float(rng.uniform(10, 38))
            x += math.cos(ang) * step
            y += math.sin(ang) * step
            pts.append((x, y))
        line_wrap(dr, pts, (0.32, 0.33, 0.30, 130), 1)
        line_wrap(dh, pts, 90, 2)
    # 涂层剥落：露出灰色水泥底
    for _ in range(120):
        cx, cy = float(rng.uniform(0, SIZE)), float(rng.uniform(0, SIZE))
        rx, ry = float(rng.uniform(2, 10)), float(rng.uniform(1.5, 7))
        ang = float(rng.uniform(-math.pi, math.pi))
        col = (0.46, 0.45, 0.41, int(rng.integers(110, 190)))
        poly_wrap(dr, rot_ellipse_pts(cx, cy, rx, ry, ang, 8), col)
        poly_wrap(dh, rot_ellipse_pts(cx, cy, rx, ry, ang, 8), 115)
    img = alpha_over(base, ov)
    h = 0.45 * trowel + 0.30 * blur_wrap(np.asarray(hm, np.float32) / 255.0, 0.8) + 0.15 * mid + 0.10 * grain
    normal = normal_from_height(h, 2.3)
    return to_img(img), normal, {"family": "lighthouse", "note": "灯塔白漆：石灰涂层+雨痕+龟裂剥落"}


def make_lighthouse_red() -> tuple[Image.Image, Image.Image, dict]:
    """灯塔红带：氧化铁红漆、褪色泛白、掉漆露铁与锈水垂痕。"""
    rng = np.random.default_rng(61909)
    xg = np.arange(SIZE, dtype=np.float32)[None, :] / SIZE
    yg = np.arange(SIZE, dtype=np.float32)[:, None] / SIZE
    macro = spectral_noise(2.4, 6901)
    mid = spectral_noise(1.8, 6902)
    grain = spectral_noise(0.9, 6903, lowcut=26)
    fade = smoothstep(0.48, 0.86, spectral_noise(2.7, 6904))
    base = ramp(0.42 * macro + 0.28 * mid + 0.30 * fade, [
        (0.00, (0.230, 0.060, 0.050)),
        (0.30, (0.360, 0.085, 0.065)),
        (0.55, (0.500, 0.130, 0.095)),
        (0.78, (0.600, 0.245, 0.165)),
        (1.00, (0.660, 0.365, 0.255)),
    ])
    streak = spectral_noise(1.7, 6905, aniso=(0.45, 3.4), lowcut=2)
    rust_streak = smoothstep(0.60, 0.90, blur_wrap(streak, 1.2))
    base = mix_c(base, (0.245, 0.100, 0.065), rust_streak * 0.38)
    base = multiply(base, 0.88 + 0.22 * grain)

    ov = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    hm = Image.new("L", (SIZE, SIZE), 0)
    dh = ImageDraw.Draw(hm)
    # 水平板缝 + 铆钉：每 256px 一道，符合灯塔钢/木箍带构造
    for row in range(4):
        y0 = row * 256.0 + 128.0
        line_wrap(dr, [(0, y0 + 2.4), (SIZE, y0 + 2.4)], (0.14, 0.045, 0.040, 190), 3)
        line_wrap(dr, [(0, y0 - 1.6), (SIZE, y0 - 1.6)], (0.74, 0.44, 0.33, 95), 1)
        line_wrap(dh, [(0, y0), (SIZE, y0)], 40, 4)
        for k in range(32):
            x = k * 32.0 + 16.0
            ellipse_wrap(dr, x + 1.2, y0 + 5.2, 3.2, 2.2, (0.12, 0.04, 0.035, 170))
            ellipse_wrap(dr, x, y0, 3.0, 2.4, (0.35, 0.16, 0.11, 220))
            ellipse_wrap(dr, x - 0.8, y0 - 0.8, 1.3, 1.0, (0.78, 0.52, 0.38, 165))
            ellipse_wrap(dh, x, y0, 3.5, 3.0, 210)
    # 掉漆斑：外圈暗锈、内芯裸铁灰
    for _ in range(420):
        cx, cy = float(rng.uniform(0, SIZE)), float(rng.uniform(0, SIZE))
        rx = float(rng.uniform(1.8, 7.5))
        ry = rx * float(rng.uniform(0.5, 1.0))
        ang = float(rng.uniform(-math.pi, math.pi))
        poly_wrap(dr, rot_ellipse_pts(cx, cy, rx, ry, ang, 8), (0.185, 0.070, 0.050, int(rng.integers(150, 220))))
        if rng.random() < 0.55:
            poly_wrap(dr, rot_ellipse_pts(cx - 0.6, cy - 0.5, rx * 0.50, ry * 0.42, ang, 7), (0.34, 0.31, 0.27, 190))
        poly_wrap(dh, rot_ellipse_pts(cx, cy, rx, ry, ang, 8), 120)
    # 划痕
    for _ in range(120):
        x, y = float(rng.uniform(0, SIZE)), float(rng.uniform(0, SIZE))
        ang = float(rng.normal(math.pi / 2, 0.9))
        ln = float(rng.uniform(8, 42))
        line_wrap(dr, [(x, y), (x + math.cos(ang) * ln, y + math.sin(ang) * ln)], (0.72, 0.46, 0.36, 80), 1)
    img = alpha_over(base, ov)
    h = 0.40 * blur_wrap(np.asarray(hm, np.float32) / 255.0, 0.7) + 0.28 * macro + 0.18 * mid + 0.14 * grain
    normal = normal_from_height(h, 3.8)
    return to_img(img), normal, {"family": "lighthouse", "note": "灯塔红漆：氧化铁红+褪色+板缝铆钉+掉漆"}


def make_lighthouse_glass() -> tuple[Image.Image, Image.Image, dict]:
    """灯室玻璃：深青绿旧玻璃、雨痕/盐雾、细波纹与局部暖色内反射。"""
    rng = np.random.default_rng(61910)
    macro = spectral_noise(2.6, 7001)
    mid = spectral_noise(2.1, 7002)
    grain = spectral_noise(1.0, 7003, lowcut=28)
    base = ramp(0.55 * macro + 0.30 * mid + 0.15 * grain, [
        (0.00, (0.025, 0.060, 0.070)),
        (0.32, (0.055, 0.125, 0.140)),
        (0.62, (0.095, 0.205, 0.220)),
        (0.85, (0.175, 0.300, 0.300)),
        (1.00, (0.290, 0.390, 0.365)),
    ])
    # 竖向雨水/盐雾痕
    streak = spectral_noise(1.8, 7004, aniso=(0.45, 3.8), lowcut=2)
    mist = smoothstep(0.58, 0.90, blur_wrap(streak, 1.3))
    base = mix_c(base, (0.385, 0.475, 0.445), mist * 0.42)
    # 暖色内部灯光反射（不是自发光，靠贴图加一点暖色，让灯室不死黑）
    glow = smoothstep(0.70, 0.94, spectral_noise(3.1, 7005, lowcut=2))
    base = mix_c(base, (0.60, 0.45, 0.22), glow * 0.26)
    base = multiply(base, 0.90 + 0.18 * grain)

    ov = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    hm = Image.new("L", (SIZE, SIZE), 0)
    dh = ImageDraw.Draw(hm)
    # 斜向划痕与雨滴挂痕
    for _ in range(180):
        x, y = float(rng.uniform(0, SIZE)), float(rng.uniform(0, SIZE))
        ang = float(rng.normal(0.25, 0.25))
        ln = float(rng.uniform(8, 42))
        line_wrap(dr, [(x, y), (x + math.cos(ang) * ln, y + math.sin(ang) * ln)], (0.55, 0.63, 0.60, 65), 1)
    for _ in range(160):
        cx, cy = float(rng.uniform(0, SIZE)), float(rng.uniform(0, SIZE))
        ellipse_wrap(dr, cx, cy, float(rng.uniform(1.0, 2.6)), float(rng.uniform(2.0, 6.0)), (0.62, 0.70, 0.66, 80))
    # 玻璃波浪起伏（旧玻璃不平整）
    wave = spectral_noise(2.1, 7006, lowcut=4)
    h = 0.55 * wave + 0.25 * mid + 0.20 * grain
    normal = normal_from_height(h, 1.8)
    return to_img(base), normal, {"family": "lighthouse", "note": "灯室玻璃：深青旧玻璃+雨痕盐雾+暖反光"}


def make_lighthouse_metal() -> tuple[Image.Image, Image.Image, dict]:
    """镀锌钢：冷灰锌花、锈水垂痕、划伤与螺栓接缝，用于灯塔顶盖/栏杆。"""
    rng = np.random.default_rng(61911)
    macro = spectral_noise(2.3, 7101)
    spangle = spectral_noise(1.6, 7102, lowcut=6)
    mid = spectral_noise(1.8, 7103)
    grain = spectral_noise(0.9, 7104, lowcut=28)
    base = ramp(0.42 * macro + 0.30 * spangle + 0.16 * mid + 0.12 * grain, [
        (0.00, (0.230, 0.250, 0.255)),
        (0.32, (0.350, 0.375, 0.380)),
        (0.58, (0.455, 0.480, 0.480)),
        (0.80, (0.565, 0.580, 0.570)),
        (1.00, (0.660, 0.665, 0.640)),
    ])
    streak = spectral_noise(1.8, 7105, aniso=(0.50, 3.4), lowcut=2)
    rust = smoothstep(0.66, 0.92, blur_wrap(streak, 1.2))
    base = mix_c(base, (0.36, 0.22, 0.13), rust * 0.44)
    patch = smoothstep(0.64, 0.90, spectral_noise(2.6, 7106))
    base = mix_c(base, (0.30, 0.27, 0.23), patch * 0.26)
    base = multiply(base, 0.88 + 0.22 * grain)

    ov = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    hm = Image.new("L", (SIZE, SIZE), 0)
    dh = ImageDraw.Draw(hm)
    # 接缝与铆钉（每 512px 一道竖缝+横缝）
    for k in (0, 512):
        line_wrap(dr, [(k + 2.0, 0), (k + 2.0, SIZE)], (0.12, 0.14, 0.145, 160), 2)
        line_wrap(dr, [(k - 1.0, 0), (k - 1.0, SIZE)], (0.76, 0.78, 0.76, 85), 1)
        line_wrap(dr, [(0, k + 2.0), (SIZE, k + 2.0)], (0.12, 0.14, 0.145, 160), 2)
        line_wrap(dr, [(0, k - 1.0), (SIZE, k - 1.0)], (0.76, 0.78, 0.76, 85), 1)
        for j in range(32):
            p = j * 32.0 + 16.0
            for cx, cy in ((p, k), (k, p)):
                ellipse_wrap(dr, cx + 1.0, cy + 1.2, 2.6, 2.2, (0.12, 0.14, 0.145, 155))
                ellipse_wrap(dr, cx, cy, 2.4, 2.2, (0.56, 0.58, 0.56, 225))
                ellipse_wrap(dr, cx - 0.7, cy - 0.7, 1.0, 0.9, (0.84, 0.85, 0.82, 170))
                ellipse_wrap(dh, cx, cy, 3.0, 2.6, 205)
    # 划伤与锌花亮点
    for _ in range(220):
        x, y = float(rng.uniform(0, SIZE)), float(rng.uniform(0, SIZE))
        ang = float(rng.uniform(-math.pi, math.pi))
        ln = float(rng.uniform(6, 32))
        line_wrap(dr, [(x, y), (x + math.cos(ang) * ln, y + math.sin(ang) * ln)], (0.76, 0.78, 0.77, 80), 1)
    for _ in range(260):
        cx, cy = float(rng.uniform(0, SIZE)), float(rng.uniform(0, SIZE))
        r = float(rng.uniform(0.8, 2.2))
        ellipse_wrap(dr, cx, cy, r, r, (0.78, 0.80, 0.78, 90))
    img = alpha_over(base, ov)
    h = 0.40 * blur_wrap(np.asarray(hm, np.float32) / 255.0, 0.7) + 0.26 * spangle + 0.20 * macro + 0.14 * grain
    normal = normal_from_height(h, 2.9)
    return to_img(img), normal, {"family": "lighthouse", "note": "镀锌钢：冷灰锌花+锈水+铆钉接缝+划痕"}


# ---------------------------------------------------------------------------
# 4. 码头木（湿银灰木板）
# ---------------------------------------------------------------------------
def make_dock_wood() -> tuple[Image.Image, Image.Image, dict]:
    """码头木：竖向木板、银灰风化木纹、板缝青苔/水渍、干裂与铁钉。"""
    rng = np.random.default_rng(61912)
    xg = np.arange(SIZE, dtype=np.float32)[None, :] / SIZE
    yg = np.arange(SIZE, dtype=np.float32)[:, None] / SIZE
    # 竖向木纹：横向细、纵向长
    grain1 = spectral_noise(1.45, 7201, aniso=(0.42, 3.2), lowcut=3)
    grain2 = spectral_noise(1.9, 7202, aniso=(0.70, 2.2), lowcut=2)
    macro = spectral_noise(2.5, 7203)
    grain_f = spectral_noise(1.0, 7204, lowcut=28)
    # 8 块竖板：每块独立偏移/色调
    plank = np.floor(xg * 8.0).astype(np.int32)
    plank_shift = rng.uniform(0.0, 1.0, 8).astype(np.float32)[plank]  # (1,1024) 每板一个种子，不随 y 变
    gv = np.clip(0.45 * grain1 + 0.25 * grain2 + 0.15 * macro + 0.15 * grain_f, 0.0, 1.0)
    # 每板亮度差
    tone = 0.84 + 0.22 * rng.random(8)[plank].astype(np.float32)
    base = ramp(gv * tone, [
        (0.00, (0.070, 0.065, 0.052)),
        (0.28, (0.185, 0.172, 0.140)),
        (0.52, (0.320, 0.300, 0.250)),
        (0.75, (0.455, 0.430, 0.365)),
        (1.00, (0.590, 0.565, 0.490)),
    ])
    # 潮湿水线/青苔：板缝附近更重
    seam_x = np.abs(((xg * 8.0) % 1.0) - 0.5) * 2.0  # 缝在 x=0/1，中心 1
    seam_prox = smoothstep(0.72, 0.98, seam_x)
    wet = smoothstep(0.48, 0.86, spectral_noise(2.6, 7205))
    algae = np.clip(wet * 0.55 + seam_prox * 0.35, 0, 1)
    base = mix_c(base, (0.075, 0.105, 0.055), algae * 0.34)
    base = multiply(base, 0.85 + 0.30 * grain_f)

    ov = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    hm = Image.new("L", (SIZE, SIZE), 0)
    dh = ImageDraw.Draw(hm)
    # 板缝：8 块板，每块 128px
    for k in range(8):
        x0 = k * 128.0
        line_wrap(dr, [(x0 + 3.0, 0), (x0 + 3.0, SIZE)], (0.045, 0.042, 0.034, 235), 5)
        line_wrap(dr, [(x0 + 6.0, 0), (x0 + 6.0, SIZE)], (0.63, 0.60, 0.50, 75), 1)
        line_wrap(dr, [(x0, 0), (x0, SIZE)], (0.02, 0.02, 0.016, 235), 2)
        line_wrap(dh, [(x0 + 3, 0), (x0 + 3, SIZE)], 20, 7)
    # 纵向长干裂/木纹沟
    for _ in range(150):
        x = float(rng.uniform(0, SIZE))
        # 尽量远离板缝
        if min(x % 128.0, 128.0 - (x % 128.0)) < 10:
            continue
        y0 = float(rng.uniform(0, SIZE))
        ln = float(rng.uniform(40, 280))
        wob = float(rng.normal(0, 3.0))
        pts = [(x, y0), (x + wob * 0.4, y0 + ln * 0.5), (x + wob, y0 + ln)]
        line_wrap(dr, pts, (0.050, 0.045, 0.035, int(rng.integers(135, 220))), int(rng.integers(1, 3)))
        line_wrap(dh, pts, 55, 3)
    # 木节
    for _ in range(18):
        cx, cy = float(rng.uniform(10, SIZE - 10)), float(rng.uniform(0, SIZE))
        r = float(rng.uniform(5, 13))
        ellipse_wrap(dr, cx, cy, r * 1.05, r * 1.6, (0.12, 0.095, 0.060, 190))
        ellipse_wrap(dr, cx, cy, r * 0.70, r * 1.10, (0.24, 0.19, 0.125, 220))
        ellipse_wrap(dr, cx, cy, r * 0.35, r * 0.55, (0.09, 0.07, 0.045, 230))
        ellipse_wrap(dh, cx, cy, r * 1.1, r * 1.6, 235)
    # 铁钉：每板上下各一排（两排 y=128,640）
    for k in range(8):
        cx = k * 128.0 + 64.0
        for cy in (150.0, 662.0):
            ellipse_wrap(dr, cx + 1.5, cy + 2.0, 5.0, 4.2, (0.05, 0.045, 0.04, 170))
            ellipse_wrap(dr, cx, cy, 4.0, 3.4, (0.20, 0.19, 0.17, 245))
            ellipse_wrap(dr, cx - 1.2, cy - 1.2, 1.8, 1.4, (0.56, 0.53, 0.47, 190))
            ellipse_wrap(dr, cx + 2.0, cy + 2.5, 5.6, 4.4, (0.34, 0.18, 0.10, 50))
            ellipse_wrap(dh, cx, cy, 4.2, 3.6, 235)
    img = alpha_over(base, ov)
    # 额外叠加板缝的青苔暗绿与雨痕
    h_arr = np.asarray(hm, np.float32) / 255.0
    h = 0.42 * blur_wrap(h_arr, 0.8) + 0.24 * grain1 + 0.18 * grain2 + 0.10 * macro + 0.06 * grain_f
    normal = normal_from_height(h, 5.0)
    return to_img(img), normal, {"family": "dock", "note": "码头木：8 块竖板+干裂+木节+铁钉+板缝青苔"}


# ---------------------------------------------------------------------------
# 5. 海面（UnlitGeneric，深海蓝绿+多向涌浪+稀疏白浪）
# ---------------------------------------------------------------------------
def make_island_ocean() -> tuple[Image.Image, None, dict]:
    """海面反照率（UnlitGeneric）：周期多向波列叠低频谱扭曲，暗青底+波峰高光+稀疏白浪。"""
    xg = np.arange(SIZE, dtype=np.float32)[None, :] / SIZE
    yg = np.arange(SIZE, dtype=np.float32)[:, None] / SIZE
    # 无正弦波列：用旋转各向异性谱噪声直接做浪脊，避免十字交叉/斜纹布面感
    swell = spectral_noise(2.9, 7301, aniso=(0.30, 2.8), lowcut=2, angle=-0.62) - 0.5
    swell_b = spectral_noise(2.6, 7302, aniso=(0.42, 2.2), lowcut=3, angle=-0.38) - 0.5
    chop = spectral_noise(2.0, 7303, aniso=(0.82, 1.35), lowcut=5, angle=0.35) - 0.5
    detail = spectral_noise(1.9, 7308)
    micro = spectral_noise(1.1, 7304, lowcut=20)
    sea_iso = spectral_noise(2.2, 7309, lowcut=2) - 0.5
    # 大涌浪 + 副涌浪 + 碎浪 + 等向底色，层次自然
    h = 0.46 * swell + 0.24 * swell_b + 0.16 * chop + 0.16 * sea_iso
    h += 0.12 * (detail - 0.5) + 0.05 * (micro - 0.5)
    # 伪光照：用周期梯度近似斜上方太阳反光
    gx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5
    gy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5
    # 法线倾斜方向对光：光从左上方来
    shade = np.clip(0.5 + (-gx * 0.65 - gy * 0.65) * 8.2, 0.0, 1.0)
    h01 = np.clip(h * 1.75 + 0.5, 0.0, 1.0)
    v = np.clip(0.44 * h01 + 0.36 * shade + 0.20 * detail, 0.0, 1.0)
    base = ramp(v, [
        (0.00, (0.032, 0.115, 0.160)),
        (0.24, (0.062, 0.190, 0.240)),
        (0.48, (0.115, 0.310, 0.350)),
        (0.70, (0.210, 0.460, 0.485)),
        (0.87, (0.420, 0.650, 0.640)),
        (1.00, (0.780, 0.870, 0.840)),
    ])
    # 波峰白浪：高涌浪峰阈值 + 条纹噪声筛选，稀疏分布避免满屏雪花
    crest = smoothstep(0.68, 0.93, h01) * smoothstep(0.56, 0.82, spectral_noise(2.1, 7305, aniso=(0.55, 2.0), lowcut=2, angle=-0.5))
    foam_fine = smoothstep(0.56, 0.78, spectral_noise(1.5, 7306, lowcut=5))
    foam = np.clip(crest * (0.55 + 0.65 * foam_fine), 0.0, 1.0)
    base = mix_c(base, (0.78, 0.88, 0.86), foam * 0.85)
    # 暗流带（大面积深色带，避免整片均匀）
    dark_band = smoothstep(0.54, 0.84, spectral_noise(3.2, 7307, lowcut=2))
    base = multiply(base, 0.90 + 0.14 * (1.0 - dark_band))
    return to_img(base), None, {"family": "ocean", "note": "海面：旋转各向异性涌浪谱+碎浪+稀疏白浪"}


# ---------------------------------------------------------------------------
# VMT 文本（中文注释仅写脚本与报告；VMT 内保持 Source 兼容注释）
# ---------------------------------------------------------------------------
def vmt_lightmapped(name: str, surface: str, phong: tuple | None = None, extra: str = "") -> str:
    """生成 LightmappedGeneric VMT：按需追加 Phong/环境反射参数。"""
    lines = [
        '"LightmappedGeneric"',
        "{",
        f'\t"$basetexture" "coord2map/{name}"',
        f'\t"$bumpmap" "coord2map/{name}_n"',
        f'\t"$surfaceprop" "{surface}"',
    ]
    if phong is not None:
        exp, boost, tint, fres = phong
        lines += [
            '\t"$phong" "1"',
            f'\t"$phongexponent" "{exp}"',
            f'\t"$phongboost" "{boost}"',
            f'\t"$phongtint" "{tint}"',
            f'\t"$phongfresnelranges" "{fres}"',
        ]
    if extra:
        lines.append(extra)
    lines += ['\t"%keywords" "l4d2"', "}", ""]
    return "\n".join(lines)


def build_vmt_texts() -> dict[str, str]:
    """生成全部海岛 VMT 文本；名字与 coord2map.mjs 接线保持一一对应。"""
    vmts: dict[str, str] = {}
    vmts["coast_grass"] = vmt_lightmapped("coast_grass", "grass")
    vmts["coast_grass_b"] = vmt_lightmapped("coast_grass_b", "grass")
    vmts["coast_moss"] = vmt_lightmapped("coast_moss", "grass")
    vmts["coast_dirt"] = vmt_lightmapped("coast_dirt", "dirt")
    vmts["coast_rock"] = vmt_lightmapped("coast_rock", "rock")
    vmts["coast_cliff"] = vmt_lightmapped("coast_cliff", "rock")
    vmts["coast_sand"] = vmt_lightmapped(
        "coast_sand", "sand", phong=(14, 0.45, "[0.82 0.86 0.88]", "[0.12 0.35 0.9]")
    )
    vmts["coast_terrain"] = "\n".join([
        '"WorldVertexTransition"',
        "{",
        '\t"$basetexture" "coord2map/coast_grass"',
        '\t"$basetexture2" "coord2map/coast_cliff"',
        '\t"$bumpmap" "coord2map/coast_grass_n"',
        '\t"$bumpmap2" "coord2map/coast_cliff_n"',
        '\t"$surfaceprop" "grass"',
        '\t"%keywords" "l4d2"',
        "}",
        "",
    ])
    vmts["lighthouse_white"] = vmt_lightmapped(
        "lighthouse_white", "concrete", phong=(10, 0.20, "[0.85 0.86 0.82]", "[0.15 0.45 0.9]")
    )
    vmts["lighthouse_red"] = vmt_lightmapped(
        "lighthouse_red", "metal", phong=(16, 0.35, "[0.88 0.76 0.70]", "[0.10 0.30 0.8]")
    )
    vmts["lighthouse_metal"] = vmt_lightmapped(
        "lighthouse_metal", "metal", phong=(18, 0.70, "[0.72 0.75 0.78]", "[0.08 0.28 0.7]")
    )
    glass_extra = "\n".join([
        '\t"$envmap" "env_cubemap"',
        '\t"$envmaptint" "[0.45 0.60 0.65]"',
        '\t"$envmapcontrast" "1.0"',
    ])
    vmts["lighthouse_glass"] = vmt_lightmapped(
        "lighthouse_glass", "glass",
        phong=(90, 1.50, "[0.70 0.85 0.90]", "[0.10 0.35 1.0]"),
        extra=glass_extra,
    )
    vmts["dock_wood"] = vmt_lightmapped(
        "dock_wood", "wood", phong=(18, 0.40, "[0.76 0.72 0.64]", "[0.10 0.30 0.8]")
    )
    vmts["island_ocean"] = "\n".join([
        '"UnlitGeneric"',
        "{",
        '\t"$basetexture" "coord2map/island_ocean"',
        '\t"$color" "[1 1 1]"',
        '\t"$surfaceprop" "water"',
        '\t"$vertexcolor" "1"',
        '\t"$vertexalpha" "1"',
        '\t"$basetexturetransform" "center .5 .5 scale 0.14 0.14 rotate 0 translate 0 0"',
        '\t"%keywords" "l4d2"',
        "}",
        "",
    ])
    return vmts


# ---------------------------------------------------------------------------
# VTF 写入与清单
# ---------------------------------------------------------------------------
def write_vtf_bgr(path: Path, img: Image.Image, normal: bool = False) -> None:
    """写未压缩 BGR888 VTF（带完整 mip 链），法线图置 NORMAL 标志。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    img = img.convert("RGB")
    w, h = img.size
    flags = VTFFlags.NORMAL if normal else VTFFlags(0)
    vtf = VTF(w, h, version=(7, 4), flags=flags, fmt=ImageFormats.BGR888, bump_scale=1.0)
    frame = vtf.get()
    arr = np.asarray(img, np.uint8)[:, :, ::-1].copy()  # RGB → BGR，匹配 Source BGR888
    frame.copy_from(arr.tobytes(), ImageFormats.BGR888)
    vtf.compute_mipmaps()
    with open(path, "wb") as f:
        vtf.save(f)


def md5_file(path: Path) -> str:
    """返回文件 MD5，清单与报告引用。"""
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def image_stats(img: Image.Image) -> dict:
    """统计反照率均色、亮度均值与 5/50/95 分位，供报告核对。"""
    arr = np.asarray(img.convert("RGB"), np.float32)
    lum = arr @ np.array([0.299, 0.587, 0.114], np.float32)
    q = np.percentile(lum, [5, 50, 95])
    return {
        "avg_rgb": [round(float(x), 1) for x in arr.reshape(-1, 3).mean(axis=0)],
        "luma_mean": round(float(lum.mean()), 2),
        "luma_p5": round(float(q[0]), 2),
        "luma_p50": round(float(q[1]), 2),
        "luma_p95": round(float(q[2]), 2),
        "size": list(img.size),
    }


def make_sheet(items: list[tuple[str, Image.Image]], path: Path, cols: int = 4, cell: int = 320) -> None:
    """生成带标签的材质总览拼板，方便肉眼检查配色与纹理层次。"""
    rows = int(math.ceil(len(items) / cols))
    bar = 26
    sheet = Image.new("RGB", (cols * cell, rows * (cell + bar)), (22, 22, 22))
    dr = ImageDraw.Draw(sheet)
    for i, (name, im) in enumerate(items):
        x = (i % cols) * cell
        y = (i // cols) * (cell + bar)
        sheet.paste(im.convert("RGB").resize((cell, cell), Image.LANCZOS), (x, y + bar))
        dr.text((x + 8, y + 6), name, fill=(238, 238, 232))
    sheet.save(path, quality=92)


def make_tile_sheet(items: list[tuple[str, Image.Image]], path: Path, names: list[str] | None = None, cell: int = 320) -> None:
    """生成 2×2 无缝平铺检查图（只抽指定材质），重点看边界十字接缝。"""
    pick = [(n, im) for n, im in items if (names is None or n in names)]
    cols = min(3, len(pick))
    rows = int(math.ceil(len(pick) / cols))
    bar = 26
    sheet = Image.new("RGB", (cols * cell, rows * (cell + bar)), (22, 22, 22))
    dr = ImageDraw.Draw(sheet)
    for i, (name, im) in enumerate(pick):
        tile = Image.new("RGB", (im.width * 2, im.height * 2))
        for ty in range(2):
            for tx in range(2):
                tile.paste(im.convert("RGB"), (tx * im.width, ty * im.height))
        x = (i % cols) * cell
        y = (i // cols) * (cell + bar)
        sheet.paste(tile.resize((cell, cell), Image.LANCZOS), (x, y + bar))
        dr.text((x + 8, y + 6), name + " 2x2", fill=(238, 238, 232))
    sheet.save(path, quality=92)


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------
def main() -> int:
    ap = argparse.ArgumentParser(description="R619-M8 海岛 M-P1 材质生成器")
    ap.add_argument("--game", default=str(GAME_DEFAULT), help="L4D2 安装根目录")
    ap.add_argument("--stage", default=str(STAGE_DEFAULT), help="重型临时与预览输出目录（D 盘）")
    ap.add_argument("--preview-only", action="store_true", help="只出预览与清单，不写仓库/游戏")
    args = ap.parse_args()

    game_root = Path(args.game)
    l4d_game = game_root / "left4dead2"
    stage = Path(args.stage)
    preview = stage / "preview"
    preview.mkdir(parents=True, exist_ok=True)
    game_mat = l4d_game / "materials" / "coord2map"

    # 材质名 → 生成函数 / 族（用于排序与统计）
    makers = [
        ("coast_grass", make_coast_grass), ("coast_grass_b", make_coast_grass_b),
        ("coast_moss", make_coast_moss), ("coast_dirt", make_coast_dirt),
        ("coast_rock", make_coast_rock), ("coast_cliff", make_coast_cliff),
        ("coast_sand", make_coast_sand),
        ("lighthouse_white", make_lighthouse_white), ("lighthouse_red", make_lighthouse_red),
        ("lighthouse_glass", make_lighthouse_glass), ("lighthouse_metal", make_lighthouse_metal),
        ("dock_wood", make_dock_wood), ("island_ocean", make_island_ocean),
    ]
    vmts = build_vmt_texts()
    manifest = {"materials": {}, "vmts": {}, "generated_at": "", "size": SIZE}

    albedo_items: list[tuple[str, Image.Image]] = []
    normal_items: list[tuple[str, Image.Image]] = []

    # 先生成全部图像并落预览；--preview-only 到此为止，便于目检后再部署
    generated: dict[str, tuple[Image.Image, Image.Image | None, dict]] = {}
    for name, fn in makers:
        albedo, normal, meta = fn()
        generated[name] = (albedo, normal, meta)
        albedo_items.append((name, albedo))
        if normal is not None:
            normal_items.append((name + "_n", normal))
        albedo.save(preview / f"{name}.png")
        if normal is not None:
            normal.save(preview / f"{name}_n.png")

    make_sheet(albedo_items, preview / "sheet_albedo.jpg", cols=4, cell=320)
    make_sheet(normal_items, preview / "sheet_normal.jpg", cols=4, cell=280)
    make_tile_sheet(albedo_items, preview / "sheet_tile_2x2.jpg", names=[
        "coast_grass", "coast_cliff", "coast_sand", "lighthouse_white", "dock_wood", "island_ocean",
    ])

    if not args.preview_only:
        REPO_MAT.mkdir(parents=True, exist_ok=True)
        game_mat.mkdir(parents=True, exist_ok=True)
        for name, (albedo, normal, meta) in generated.items():
            # 1) 反照率 VTF 写入仓库本地 materials（.vtf 不入 git）并复制到游戏 loose
            alb_path = REPO_MAT / f"{name}.vtf"
            write_vtf_bgr(alb_path, albedo, normal=False)
            shutil.copy2(alb_path, game_mat / alb_path.name)
            entry = {"note": meta["note"], "family": meta["family"], "md5_vtf": md5_file(alb_path), "size": alb_path.stat().st_size, "stats": image_stats(albedo)}
            # 2) 法线 VTF
            if normal is not None:
                n_path = REPO_MAT / f"{name}_n.vtf"
                write_vtf_bgr(n_path, normal, normal=True)
                shutil.copy2(n_path, game_mat / n_path.name)
                entry["md5_normal"] = md5_file(n_path)
                entry["normal_size"] = n_path.stat().st_size
            manifest["materials"]["coord2map/" + name] = entry
        # 3) VMT 文本：仓库 materials 与游戏 loose 都写一份
        for vname, text in vmts.items():
            p_repo = REPO_MAT / f"{vname}.vmt"
            p_repo.write_text(text, encoding="utf-8")
            shutil.copy2(p_repo, game_mat / p_repo.name)
            manifest["vmts"]["coord2map/" + vname] = {"md5_vmt": md5_file(p_repo), "size": p_repo.stat().st_size}
        manifest["deployed_to"] = str(game_mat)
        # 4) 清单写到阶段目录与仓库报告统计路径（后者由主流程移动/引用）
        import datetime
        manifest["generated_at"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        text = json.dumps(manifest, ensure_ascii=False, indent=2)
        (stage / "r619_island_materials_manifest.json").write_text(text, encoding="utf-8")
        (preview / "r619_island_materials_manifest.json").write_text(text, encoding="utf-8")
    else:
        print("[R619-M8] 预览模式：已生成预览图，未写入仓库/游戏目录")

    for name, (_a, _n, meta) in generated.items():
        st = image_stats(_a)
        print(f"[R619-M8] {name:18s} {meta['family']:10s} luma={st['luma_mean']:.1f} p5/p50/p95={st['luma_p5']:.0f}/{st['luma_p50']:.0f}/{st['luma_p95']:.0f} note={meta['note']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())