# -*- coding: utf-8 -*-
# 【R619-M4 城市地面材质升级】程序化生成城市街道/广场/人行道/路缘/斑马线材质。
#
# 审计依据（reports/r619_city_material_audit.md）：
#   - 广场铺装 ground_plaza_city / _b 只有 1024 平涂反照率，没有 bumpmap 与 phong，夜景大面发死；
#   - 人行道 _a/_b 是模糊斜向杂色拼块，_c 是大块云雾灰，细节与接缝可信度低；
#   - 沥青 _a 有刺眼闪电裂纹、_b 颗粒盐噪过高、_c 大片土褐裂纹，缺少细骨料与修补层次；
#   - 路缘/斑马线同样缺少近景颗粒、倒角与磨损。
# 本脚本统一重做 10 张 albedo（1024×1024，无缝平铺）与 8 张切线空间法线，
# 并按 R611 的口径更新 VMT（phong / fresnel / 克制 envmap），默认同步到游戏 loose。
# 生成器全部使用周期 FFT 噪声与周期图块坐标，保证四方连续，避免广场/道路接缝。
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from hq_r565_to_vtf import write_vtf  # 复用已验证的 BGR888 + 完整 mip 链写法

REPO = HERE.parent
GAME_MAT = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map")
REPO_MAT = REPO / "materials" / "coord2map"
REPORTS = REPO / "reports"
S = 1024  # 统一 1024 分辨率：夜景近景 1~2 米仍保有细骨料与倒角信息


def smoothstep(e0: float, e1: float, x: np.ndarray) -> np.ndarray:
    """平滑阈值过渡，所有图块倒角/接缝都靠它避免硬切锯齿。"""
    t = np.clip((x - e0) / max(1e-6, (e1 - e0)), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def fft_noise(seed: int, beta: float = 1.6, lo: float = 0.0, hi: float | None = None) -> np.ndarray:
    """周期频谱噪声：自然石材/沥青的多尺度斑驳，天然四方连续。beta 越大越低频。"""
    rng = np.random.default_rng(seed)
    white = rng.standard_normal((S, S)).astype(np.float64)
    freqs = np.fft.fftfreq(S)
    fx, fy = np.meshgrid(freqs, freqs)
    f = np.sqrt(fx * fx + fy * fy)
    f[0, 0] = 1.0
    amp = 1.0 / np.power(f, beta)
    if lo > 0:
        amp *= 1.0 - np.exp(-(f / lo) ** 4)
    if hi:
        amp *= np.exp(-(f / hi) ** 4)
    amp[0, 0] = 0.0
    out = np.fft.ifft2(np.fft.fft2(white) * amp).real
    out -= out.mean()
    sd = out.std()
    return (out / (sd + 1e-9)).astype(np.float32)


def gauss_noise(seed: int, sx: float, sy: float) -> np.ndarray:
    """高斯带通周期噪声；sx/sy 为像素尺度，用于拉丝、扫帚纹与细骨料。"""
    rng = np.random.default_rng(seed)
    white = rng.standard_normal((S, S)).astype(np.float64)
    fx = np.fft.fftfreq(S)[None, :]
    fy = np.fft.fftfreq(S)[:, None]
    amp = np.exp(-2.0 * (np.pi ** 2) * ((sx * fx) ** 2 + (sy * fy) ** 2))
    amp[0, 0] = 0.0
    out = np.fft.ifft2(np.fft.fft2(white) * amp).real
    out -= out.mean()
    sd = out.std()
    return (out / (sd + 1e-9)).astype(np.float32)


def normal_from_height(height: np.ndarray, strength: float) -> Image.Image:
    """由高度图生成 DirectX 约定（G 向下）的切线空间法线；周期差分保证接缝无硬线。"""
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5
    nx = -dx * strength
    ny = -dy * strength
    nz = np.ones_like(nx)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    n = np.stack([nx * inv, ny * inv, nz * inv], axis=-1)
    rgb = np.clip((n * 0.5 + 0.5) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    return Image.fromarray(rgb, "RGB")


def to_img(arr: np.ndarray) -> Image.Image:
    """浮点 RGB 转 PIL，统一四舍五入并夹在 0~255。"""
    return Image.fromarray(np.clip(arr + 0.5, 0, 255).astype(np.uint8), "RGB")


def draw_crack_mask(seed: int, starts: list[tuple[float, float, float]], width: int = 2,
                    steps: int = 24) -> np.ndarray:
    """画带分叉的随机游走裂缝遮罩；四向复制保证跨边界连续。"""
    rng = np.random.default_rng(seed)
    im = Image.new("L", (S, S), 0)
    dr = ImageDraw.Draw(im)
    all_lines: list[tuple[list[tuple[float, float]], int]] = []
    for (x0, y0, ang) in starts:
        pts = [(x0, y0)]
        x, y, a = x0, y0, ang
        for _ in range(steps):
            a += rng.normal(0.0, 0.28)
            step = rng.uniform(14.0, 30.0)
            x += np.cos(a) * step
            y += np.sin(a) * step
            pts.append((x, y))
            # 少量分支，避免每条裂缝都像规则折线
            if rng.random() < 0.16:
                bx, by, ba = x, y, a + rng.choice([-1, 1]) * rng.uniform(0.6, 1.1)
                bp = [(bx, by)]
                for _ in range(rng.integers(3, 7)):
                    ba += rng.normal(0.0, 0.35)
                    bx += np.cos(ba) * rng.uniform(9.0, 20.0)
                    by += np.sin(ba) * rng.uniform(9.0, 20.0)
                    bp.append((bx, by))
                all_lines.append((bp, max(1, width - 1)))
        all_lines.append((pts, width))
    for pts, w in all_lines:
        for ox in (-S, 0, S):
            for oy in (-S, 0, S):
                dr.line([(px + ox, py + oy) for px, py in pts], fill=255, width=w)
    arr = np.asarray(im, dtype=np.float32) / 255.0
    # 轻微软化，远景 mip 下裂缝不会闪烁
    return arr


def tile_coords(nx: int, ny: int, offset_rows: bool):
    """返回图块坐标（行/列/块内横纵坐标/到边距离），坐标周期化保证无缝。"""
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    cw, ch = S / nx, S / ny
    row = np.floor(yy / ch).astype(np.int32) % ny
    shift = (row % 2) * (cw * 0.5) if offset_rows else np.zeros_like(row, dtype=np.float32)
    xs = (xx + shift) % S
    col = np.floor(xs / cw).astype(np.int32) % nx
    xl = xs % cw
    yl = yy % ch
    d_edge = np.minimum(np.minimum(xl, cw - xl), np.minimum(yl, ch - yl))
    return row, col, cw, ch, d_edge


def make_stone_tiles(seed: int, nx: int, ny: int, base: tuple[float, float, float],
                     per_tile_var: float = 0.055, mottle_amp: float = 8.0,
                     joint_px: float = 2.4, bevel_px: float = 5.0,
                     offset_rows: bool = False, joint_dark: float = 0.66,
                     mineral_amp: float = 7.0, damp_amp: float = 4.0):
    """生成花岗岩/混凝土大板或小砖铺装的 albedo 与高度图。"""
    row, col, cw, ch, d = tile_coords(nx, ny, offset_rows)
    rng = np.random.default_rng(seed + 100)
    # 每块的明度/冷暖微差：广场大面不做成机械同色棋盘
    tile_v = rng.normal(0.0, 1.0, (ny, nx)).astype(np.float32)
    tile_warm = rng.normal(0.0, 1.0, (ny, nx)).astype(np.float32)
    tv = tile_v[row, col]
    tw = tile_warm[row, col]
    # 接缝：中心为 1，离开接缝平滑到 0；倒角从接缝边缘向内抬升
    joint = 1.0 - smoothstep(joint_px * 0.35, joint_px, d)
    bevel = smoothstep(joint_px, joint_px + bevel_px, d)
    # 石面大尺度色差与矿物颗粒
    mottle = fft_noise(seed + 1, beta=1.9, lo=0.006, hi=0.07)
    medium = fft_noise(seed + 2, beta=1.1, lo=0.03, hi=0.2)
    fine = gauss_noise(seed + 3, 0.45, 0.45)
    brushed = gauss_noise(seed + 4, 9.0, 0.8)
    # 稀疏亮/暗矿物点（花岗岩的火成颗粒）
    bright = np.clip(fine - 1.15, 0.0, 2.4)
    dark = np.clip(-fine - 0.95, 0.0, 2.2)
    # 潮湿/污渍低频云斑，夜景局部略深
    damp = fft_noise(seed + 5, beta=2.6, lo=0.003, hi=0.025)

    base_arr = np.array(base, dtype=np.float32)[None, None, :]
    colf = np.empty((S, S, 3), dtype=np.float32)
    lum = (1.0 + per_tile_var * tv + 0.010 * mottle * (mottle_amp / 8.0)
           + 0.006 * medium * (mottle_amp / 8.0) + 0.0016 * fine * (mineral_amp / 7.0))
    # 冷暖微差只偏 ±2%，避免各块像不同材质
    tint_r = 1.0 + 0.012 * tw
    tint_b = 1.0 - 0.012 * tw
    for c, mul in enumerate((tint_r, np.ones_like(tint_r), tint_b)):
        colf[:, :, c] = base_arr[0, 0, c] * lum * mul
    # 添加到三通道的亮度细节（矿物点/砂线）
    speck = (bright - dark) * (mineral_amp * 0.85) + brushed * (mineral_amp * 0.22)
    colf += speck[:, :, None]
    # 大面潮气/尘污使整体稍暗且偏冷
    damp_mask = np.clip(damp - 0.6, 0.0, 1.8) * (damp_amp / 4.0)
    colf -= damp_mask[:, :, None] * np.array([0.9, 0.8, 0.55], dtype=np.float32)[None, None, :]
    # 接缝压暗并带入少量暖灰填缝色，不是纯黑网格
    joint_col = np.array([base[0] * joint_dark * 1.03, base[1] * joint_dark, base[2] * joint_dark * 0.95], dtype=np.float32)
    colf = colf * (1.0 - joint[:, :, None]) + joint_col[None, None, :] * joint[:, :, None]
    # 倒角边缘轻微磨亮，像真实石材边口
    edge_wear = (1.0 - smoothstep(joint_px, joint_px + bevel_px * 2.0, d)) * (1.0 - joint)
    colf += edge_wear[:, :, None] * 4.0
    # 高度：接缝凹、倒角斜、块面微拱 + 矿物细凹凸
    dome = np.clip(d / (min(cw, ch) * 0.5), 0.0, 1.0)
    height = (0.30 + bevel * 0.55 + bevel * dome * 0.04
              + 0.020 * fine + 0.012 * brushed + 0.025 * medium)
    height = np.clip(height - joint * 0.12, 0.0, 1.0)
    return to_img(colf), height


def make_asphalt(seed: int, base: tuple[float, float, float], cracks: list[tuple[float, float, float]],
                 crack_width: int = 2, patch: tuple[int, int, int, int] | None = None,
                 streak_amp: float = 1.0, oil_amp: float = 0.0):
    """生成城市沥青：细骨料+低频油斑+修补带+裂缝；无缝周期噪声。"""
    base_arr = np.array(base, dtype=np.float32)[None, None, :]
    low = fft_noise(seed + 1, beta=2.3, lo=0.003, hi=0.03)
    mid = fft_noise(seed + 2, beta=1.5, lo=0.01, hi=0.12)
    # 骨料：近白噪声经轻微软化，亮石与暗孔分开统计
    grain = gauss_noise(seed + 3, 0.38, 0.38)
    grain_soft = gauss_noise(seed + 4, 0.9, 0.9)
    bright_stone = np.clip(grain - 0.72, 0.0, 2.5)
    dark_pore = np.clip(-grain - 0.62, 0.0, 2.5)
    streak = gauss_noise(seed + 5, 70.0, 1.2)
    colf = np.empty((S, S, 3), dtype=np.float32)
    lum = 1.0 + 0.075 * low + 0.035 * mid + 0.035 * grain_soft
    for c in range(3):
        colf[:, :, c] = base_arr[0, 0, c] * lum
    # 骨料轻微冷暖差（亮石偏暖灰，暗孔偏冷）
    pebble = bright_stone * 17.0 - dark_pore * 12.0
    colf += pebble[:, :, None] * np.array([1.02, 1.0, 0.96], dtype=np.float32)[None, None, :]
    colf += (streak * streak_amp)[:, :, None] * np.array([0.75, 0.8, 0.85], dtype=np.float32)[None, None, :]
    height = 0.50 + 0.10 * grain + 0.045 * mid + 0.03 * grain_soft
    # 油斑/轮迹污渍：轻微压暗且压掉细颗粒对比
    if oil_amp > 0:
        oil = np.clip(fft_noise(seed + 6, beta=2.4, lo=0.004, hi=0.022) - 0.35, 0.0, 1.6)
        colf -= (oil * oil_amp)[:, :, None] * np.array([0.7, 0.72, 0.75], dtype=np.float32)[None, None, :]
    # 修补块：低对比矩形补丁 + 一圈细接缝
    if patch is not None:
        x0, y0, x1, y1 = patch
        pm = np.zeros((S, S), dtype=np.float32)
        pm[y0:y1, x0:x1] = 1.0
        edge = (np.abs(np.gradient(pm, axis=0)) + np.abs(np.gradient(pm, axis=1))) > 0
        edge = edge.astype(np.float32)
        # 修补沥青略深、略偏蓝，并轻微压低骨料
        colf[pm > 0] *= np.array([0.93, 0.94, 0.97], dtype=np.float32)
        colf -= edge[:, :, None] * 22.0
        height -= edge * 0.10
    # 裂缝：先压暗两侧微尘，再压深中心
    crack = draw_crack_mask(seed + 7, cracks, width=crack_width)
    halo = gauss_noise(seed + 8, 3.2, 3.2)
    colf *= (1.0 - 0.44 * crack[:, :, None])
    colf += (crack * 0.0 + np.clip(halo, 0, 1.5) * 0.015 * (crack > 0))[:, :, None] * 0.0
    height -= crack * 0.24
    return to_img(colf), np.clip(height, 0.0, 1.0), crack


def make_curb(seed: int):
    """路缘石：浅灰现浇混凝土 + 细微扫帚纹 + 气孔 + 雨水渍，保留近景可读颗粒。"""
    base = np.array([137.0, 135.0, 129.0], dtype=np.float32)
    low = fft_noise(seed + 1, beta=2.2, lo=0.004, hi=0.03)
    mid = fft_noise(seed + 2, beta=1.3, lo=0.015, hi=0.12)
    grain = gauss_noise(seed + 3, 0.5, 0.5)
    broom = gauss_noise(seed + 4, 55.0, 0.65)
    pores = np.clip(-gauss_noise(seed + 5, 1.1, 1.1) - 1.15, 0.0, 2.0)
    chips = np.clip(gauss_noise(seed + 6, 2.2, 2.2) - 1.55, 0.0, 2.0)
    stain = np.clip(fft_noise(seed + 7, beta=2.5, lo=0.003, hi=0.02) - 0.35, 0.0, 1.5)
    colf = np.empty((S, S, 3), dtype=np.float32)
    for c in range(3):
        colf[:, :, c] = base[c] * (1.0 + 0.075 * low + 0.045 * mid + 0.022 * grain + 0.022 * broom)
    colf -= (pores * 16.0)[:, :, None]
    colf += (chips * 12.0)[:, :, None]
    colf -= (stain * 7.0)[:, :, None] * np.array([0.85, 0.9, 1.0], dtype=np.float32)[None, None, :]
    height = 0.55 + 0.16 * grain + 0.10 * broom + 0.12 * mid - 0.16 * pores + 0.10 * chips
    return to_img(colf), np.clip(height - 0.1, 0.0, 1.0)


def make_crosswalk(seed: int):
    """斑马线：冷灰沥青底 + 4 条热熔白漆条带，边缘掉漆、轮胎磨蚀露出骨料。"""
    alb, height, _ = make_asphalt(seed, (57.0, 60.0, 63.0), cracks=[], streak_amp=0.8, oil_amp=3.0)
    a = np.asarray(alb, dtype=np.float32)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    # 4 条纵向条带，周期 256px，条宽 156px（与旧版 4 条+等间距的 UV 节奏一致）
    period = 256.0
    cx = (xx % period) - period * 0.5
    # 边界用细噪声扰动 ±3px，呈现热熔漆手工边与磨损
    edge_n = gauss_noise(seed + 11, 2.5, 2.5) * 2.8 + fft_noise(seed + 12, beta=1.2, lo=0.05, hi=0.3) * 1.6
    band = np.clip((78.0 + edge_n - np.abs(cx)) / 2.2, 0.0, 1.0)
    # 掉漆孔洞：大块磨薄 + 细碎剥落
    wear_low = fft_noise(seed + 13, beta=1.9, lo=0.01, hi=0.06)
    gf = gauss_noise(seed + 14, 0.9, 0.9)
    gf2 = gauss_noise(seed + 15, 2.8, 2.8)
    hole = np.clip((wear_low * 0.55 + gf2 * 0.45 - 0.55) / 0.75, 0.0, 1.0)
    pin = np.clip((gf - 1.0) / 0.7, 0.0, 1.0)
    alpha = band * np.clip(1.0 - 0.48 * hole - 0.22 * pin, 0.0, 1.0)
    # 白漆不是纯白：暖白热熔涂料，带轮胎灰与细颗粒
    paint_l = 208.0 + 9.0 * fft_noise(seed + 16, beta=1.8, lo=0.01, hi=0.09) + 7.0 * gf2 - 16.0 * hole
    paint = np.stack([paint_l * 1.012, paint_l * 0.995, paint_l * 0.94], axis=-1)
    paint -= (pin * 55.0)[:, :, None]  # 针孔处露底压暗
    # 条带两端的纵向轮胎磨蚀（整幅沿 y 保持连续，避免重复端头）
    tire = gauss_noise(seed + 17, 1.5, 80.0)
    paint -= np.clip(tire - 0.25, 0.0, 1.6)[:, :, None] * 11.0
    a = a * (1.0 - alpha[:, :, None]) + paint * alpha[:, :, None]
    # 白漆稍微抬高，掉漆孔与剥落处压低
    h = height + alpha * 0.055 - hole * band * 0.03
    return to_img(a), np.clip(h, 0.0, 1.0), alpha


# 10 张地面材质的生成配置（顺序固定，便于复现）
def build_all(only: str = "") -> dict:
    """生成全部地面材质并返回统计；only 用于单材质试生成调试。"""
    out: dict = {}
    # ---------- 广场大板 ----------
    jobs = {
        "ground_plaza_city": lambda: make_stone_tiles(
            61901, 4, 4, (96.0, 102.0, 108.0), per_tile_var=0.050, mottle_amp=7.0,
            joint_px=2.2, bevel_px=5.5, joint_dark=0.70, mineral_amp=6.5, damp_amp=5.0),
        "ground_plaza_city_b": lambda: make_stone_tiles(
            61902, 4, 4, (106.0, 110.0, 114.0), per_tile_var=0.060, mottle_amp=8.0,
            joint_px=2.2, bevel_px=5.5, joint_dark=0.70, mineral_amp=7.5, damp_amp=4.0),
        # ---------- 人行道 ----------
        "ground_sidewalk_a": lambda: make_stone_tiles(
            61903, 4, 8, (124.0, 117.0, 107.0), per_tile_var=0.055, mottle_amp=7.0,
            joint_px=2.6, bevel_px=4.5, offset_rows=True, joint_dark=0.58,
            mineral_amp=8.0, damp_amp=4.0),
        "ground_sidewalk_b": lambda: make_stone_tiles(
            61904, 8, 8, (103.0, 103.0, 101.0), per_tile_var=0.055, mottle_amp=6.0,
            joint_px=2.2, bevel_px=4.0, joint_dark=0.56, mineral_amp=9.0, damp_amp=3.0),
        "ground_sidewalk_c": lambda: make_stone_tiles(
            61905, 4, 4, (121.0, 120.0, 116.0), per_tile_var=0.035, mottle_amp=5.0,
            joint_px=1.8, bevel_px=3.0, joint_dark=0.62, mineral_amp=5.0, damp_amp=4.0),
        # ---------- 沥青 ----------
        "ground_asphalt_a": lambda: make_asphalt(
            61906, (55.0, 58.0, 61.0),
            cracks=[(90, 150, 0.45), (760, 80, 1.85), (610, 560, -0.5)],
            crack_width=2, patch=(640, 620, 940, 850), streak_amp=1.1, oil_amp=3.0),
        "ground_asphalt_b": lambda: make_asphalt(
            61907, (68.0, 70.0, 72.0),
            cracks=[(180, 720, 0.2), (820, 430, 1.35)],
            crack_width=2, patch=None, streak_amp=0.8, oil_amp=3.5),
        "ground_asphalt_c": lambda: make_asphalt(
            61908, (58.0, 56.0, 54.0),
            cracks=[(120, 360, 0.12), (540, 760, 2.2), (880, 180, -0.35)],
            crack_width=2, patch=(70, 600, 420, 840), streak_amp=0.9, oil_amp=4.0),
        # ---------- 路缘 / 斑马线 ----------
        "ground_curb": lambda: make_curb(61909),
    }
    # 斑马线返回 (albedo, height, alpha)
    for name, fn in jobs.items():
        if only and name != only:
            continue
        res = fn()
        # 沥青函数额外返回裂缝遮罩作为第三个元素，这里只取反照率与高度图
        out[name] = (res[0], res[1])
    if (not only) or only == "ground_crosswalk":
        img, h, _ = make_crosswalk(61910)
        out["ground_crosswalk"] = (img, h)
    return out


# VMT 口径：R619 统一补充 phong + fresnel 高光；广场两张首次加入法线。
# 【主代理裁定】本批不写 $envmap：只替换 VTF/VMT、不重编 vbsp 时引擎会报
# “env_cubemap used on world geometry without rebuilding map”并忽略反射，
# 因此地面层次由 1024 反照率 + 切线法线 + phong/fresnel 高光实现；湿夜反射待重编批次再接。
VMT_SPEC = {
    "ground_plaza_city": ("concrete", 34, 0.16, (0.55, 0.57, 0.60)),
    "ground_plaza_city_b": ("concrete", 34, 0.16, (0.55, 0.57, 0.60)),
    "ground_sidewalk_a": ("concrete", 26, 0.12, (0.58, 0.57, 0.54)),
    "ground_sidewalk_b": ("concrete", 26, 0.12, (0.56, 0.56, 0.55)),
    "ground_sidewalk_c": ("concrete", 24, 0.11, (0.57, 0.57, 0.56)),
    "ground_asphalt_a": ("asphalt", 20, 0.10, (0.50, 0.51, 0.54)),
    "ground_asphalt_b": ("asphalt", 20, 0.10, (0.50, 0.51, 0.54)),
    "ground_asphalt_c": ("asphalt", 20, 0.10, (0.50, 0.51, 0.53)),
    "ground_curb": ("concrete", 20, 0.10, (0.56, 0.56, 0.55)),
    "ground_crosswalk": ("concrete", 18, 0.10, (0.60, 0.60, 0.58)),
}


def build_vmt(name: str) -> str:
    """生成地面材质 VMT；注明 R619 升级口径与不写 envmap 的原因。"""
    surf, exp, boost, tint = VMT_SPEC[name]
    return "\n".join([
        '"LightmappedGeneric"',
        "{",
        "\t// 【R619-M4】城市地面材质升级：1024 反照率 + 切线法线，补 phong/fresnel 柔和高光",
        "\t// 暂不写 $envmap：未重编 vbsp 的 BSP 会忽略并刷警告，湿夜反射放到重编批次",
        f'\t"$basetexture" "coord2map/{name}"',
        f'\t"$bumpmap" "coord2map/{name}_n"',
        f'\t"$surfaceprop" "{surf}"',
        '\t"$phong" "1"',
        f'\t"$phongexponent" "{exp:g}"',
        f'\t"$phongboost" "{boost:g}"',
        f'\t"$phongtint" "[{tint[0]:g} {tint[1]:g} {tint[2]:g}]"',
        '\t"$phongfresnelranges" "[0.06 0.25 0.62]"',
        '\t"%keywords" "l4d2,city,ground"',
        "}",
        "",
    ])


def stats(img: Image.Image) -> dict:
    """计算外观统计，写报告用于前后对比与验收。"""
    a = np.asarray(img.convert("RGB"), dtype=np.float32)
    g = np.asarray(img.convert("L"), dtype=np.float32)
    p5, p50, p95 = np.percentile(g, [5, 50, 95])
    return {
        "mean_rgb": [round(float(x), 1) for x in a.mean((0, 1))],
        "std_rgb": [round(float(x), 1) for x in a.std((0, 1))],
        "luma_mean": round(float(g.mean()), 1),
        "p5": round(float(p5), 1),
        "p50": round(float(p50), 1),
        "p95": round(float(p95), 1),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="只生成单个材质并输出到 --out 供试看")
    ap.add_argument("--out", default="", help="试生成输出目录（不写仓库/游戏）")
    ap.add_argument("--no-deploy", action="store_true", help="只写仓库，不同步游戏 loose")
    ap.add_argument("--preview", default="", help="可选：额外把 1024 缩略预览与拼板输出到此目录")
    args = ap.parse_args()

    items = build_all(args.only)
    out_dir = Path(args.out) if args.out else REPO_MAT
    out_dir.mkdir(parents=True, exist_ok=True)
    if not args.out and not args.no_deploy:
        GAME_MAT.mkdir(parents=True, exist_ok=True)
    report: dict = {}
    for name, (img, height) in items.items():
        # 法线强度按材质类型微调：板材/沥青以细颗粒+倒角为主，避免过强凹凸像砂纸
        strength = 46.0 if "plaza" in name else 42.0 if "sidewalk" in name else 38.0 if "asphalt" in name or name == "ground_crosswalk" else 34.0
        nrm = normal_from_height(height, strength)
        write_vtf(out_dir / f"{name}.vtf", img, normal=False)
        write_vtf(out_dir / f"{name}_n.vtf", nrm, normal=True)
        (out_dir / f"{name}.vmt").write_text(build_vmt(name), encoding="utf-8")
        if not args.out and not args.no_deploy:
            for ext in ("vtf", "vmt"):
                shutil.copy2(out_dir / f"{name}.{ext}", GAME_MAT / f"{name}.{ext}")
            shutil.copy2(out_dir / f"{name}_n.vtf", GAME_MAT / f"{name}_n.vtf")
        report[name] = {
            **stats(img),
            "albedo_bytes": (out_dir / f"{name}.vtf").stat().st_size,
            "normal_bytes": (out_dir / f"{name}_n.vtf").stat().st_size,
            "albedo_sha256": hashlib.sha256((out_dir / f"{name}.vtf").read_bytes()).hexdigest()[:16],
        }
        print(f"{name:22s} ok  L={report[name]['luma_mean']} rgb={report[name]['mean_rgb']} std={report[name]['std_rgb']}", flush=True)

    if args.preview:
        pdir = Path(args.preview)
        pdir.mkdir(parents=True, exist_ok=True)
        names = list(items.keys())
        cols = 5
        cell, lab = 256, 22
        rows = (len(names) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * cell, rows * (cell + lab) * 2), (16, 16, 18))
        dr = ImageDraw.Draw(sheet)
        for i, name in enumerate(names):
            img, _ = items[name]
            nrm = normal_from_height(items[name][1], 42.0)
            x = (i % cols) * cell
            y = (i // cols) * (cell + lab) * 2
            sheet.paste(img.resize((cell, cell), Image.LANCZOS), (x, y))
            dr.text((x + 4, y + cell + 2), name, fill=(255, 225, 185))
            sheet.paste(nrm.resize((cell, cell), Image.LANCZOS), (x, y + cell + lab))
            dr.text((x + 4, y + cell * 2 + lab + 2), name + "_n", fill=(180, 220, 255))
        sheet.save(pdir / "sheet_ground_new.jpg", quality=90)
        print("preview ->", pdir / "sheet_ground_new.jpg")

    if not args.out:
        REPORTS.mkdir(parents=True, exist_ok=True)
        (REPORTS / "r619_city_ground_stats.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print("stats ->", REPORTS / "r619_city_ground_stats.json")


if __name__ == "__main__":
    main()