# -*- coding: utf-8 -*-
# R619-M6 城市窗玻璃与室内材质 M-P1 生成器（全中文注释）
# ============================================================================
# 背景（见 reports/r619_city_facade_audit.md 的后续待办）：
#   1) window_glass / shop_glass 旧版带烘焙斜向高光、竖向流痕与硬接缝（seam 2.5~82×）；
#   2) floor_terrazzo_n（约 80×）、wall_interior_n（约 30×）旧法线非周期，大面平铺会周期性闪硬缝；
#   3) ceiling_tile 反照率/法线接缝约 9×，旧矿棉板偏灰且 T 龙骨边界不连续；
#   4) tower_win_lit_cool 旧版 512×1024 自发光窗景较糊、光源层次弱。
#
# 设计裁定（质量优先，主代理直接裁定，不逐项请示）：
#   - 统一 1024 级 BGR888 未压缩反照率 + BGR888 法线（法线带 NORMAL 标志，DirectX G 向下），
#     全部用周期函数/周期索引构造，保证四方无缝；tower_win_lit_cool 保持 1:2 竖幅改到 1024×2048。
#   - 亮度均值回标到旧版实测值（R619-M6 审计 m6_before_stats.json），保证换材质不带偏夜景曝光；
#   - VMT 只补中文说明，不改任何参数、不新增 envmap（R613 BSP 未重编，新增 envmap 不会被烘焙）；
#   - window_glass 保留旧版“浅暖灰框+深蓝灰玻璃”的建筑角色（旧框占 22.1%、框均亮 157、玻璃区 79.2），
#     仅把框做得更挺、更有倒角，把玻璃里的斜向烘焙带换成干净竖向天光微反射；
#   - shop_glass 保留两开间橱窗+暖光货架剪影的识别特征，去掉斜带与白麻点，接缝改为真正的周期无缝；
#   - floor_terrazzo 新增细黄铜分隔条（2px+阴影槽）配胡桃木格栅墙，暖化大堂但均值与旧版 127 对齐；
#   - wall_interior 保持 2×2 浅暖灰微水泥大板、均值 189.5；ceiling_tile 保持 4×4 矿棉板+T 龙骨、均值 146.1；
#   - tower_win_lit_cool 升级为 1024×2048 现代写字楼夜景窗景：冷白线性吊灯+透视天花+工位/显示器剪影，
#     保持 UnlitGeneric 自发光与 1:2 比例，均值对齐旧版 111.6。
#
# 用法：
#   python make_r619_city_interior.py --out D:\...\staging --no-stats-final   # 仅试生成到暂存目录
#   python make_r619_city_interior.py --only window_glass --out ...           # 单材质试生成
#   python make_r619_city_interior.py                                         # 定版：写 repo 并镜像到游戏 loose
# ============================================================================
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
REPO_MAT = REPO / "materials" / "coord2map"
GAME_MAT = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2") / "materials" / "coord2map"
WORK = Path(r"D:\L4D2_Work\_r619_city_mat\m6_preview")
REPORTS = REPO / "reports"
FIGURES = REPORTS / "figures"
BEFORE_STATS = WORK / "m6_before_stats.json"
sys.path.insert(0, str(REPO / "tool"))
from hq_r565_to_vtf import write_vtf  # 复用已验证的 BGR888/srctools 落盘与法线 NORMAL 标志

S = 1024
LUMA = np.array([0.299, 0.587, 0.114], np.float32)

# 旧版反照率均值（来自 audit_m6_inputs.py 实测；用于回标亮度不漂移）
TARGET_LUMA = {
    "window_glass": 96.4,
    "shop_glass": 69.9,
    "tower_win_lit_cool": 111.6,
    "floor_terrazzo": 127.0,
    "wall_interior": 189.5,
    "ceiling_tile": 146.1,
}


# ---------------------------------------------------------------------------
# 通用周期噪声/法线/保存工具（与 R619-M5 立面生成器同口径）
# ---------------------------------------------------------------------------
def smoothstep(e0: float, e1: float, x: np.ndarray) -> np.ndarray:
    """平滑阈值过渡，用于倒角/接缝/阴影软边。"""
    t = np.clip((x - e0) / max(1e-6, (e1 - e0)), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def fft_noise(seed: int, beta: float = 1.6, lo: float = 0.0, hi: float | None = None,
              shape: tuple[int, int] | None = None) -> np.ndarray:
    """周期频谱噪声（零均值单位方差）；天然四方无缝。"""
    h, w = shape if shape else (S, S)
    rng = np.random.default_rng(seed)
    white = rng.standard_normal((h, w)).astype(np.float64)
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.fftfreq(w)[None, :]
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
    return (out / (out.std() + 1e-9)).astype(np.float32)


def gauss_noise(seed: int, sx: float, sy: float, shape: tuple[int, int] | None = None) -> np.ndarray:
    """高斯带通周期噪声；sx/sy 为像素尺度（竖向拉丝取 sx 小、sy 大）。"""
    h, w = shape if shape else (S, S)
    rng = np.random.default_rng(seed)
    white = rng.standard_normal((h, w)).astype(np.float64)
    fx = np.fft.fftfreq(w)[None, :]
    fy = np.fft.fftfreq(h)[:, None]
    amp = np.exp(-2.0 * (np.pi ** 2) * ((sx * fx) ** 2 + (sy * fy) ** 2))
    amp[0, 0] = 0.0
    out = np.fft.ifft2(np.fft.fft2(white) * amp).real
    out -= out.mean()
    return (out / (out.std() + 1e-9)).astype(np.float32)


def normal_map(height: np.ndarray, strength: float) -> Image.Image:
    """周期高度场 → 切线法线（DirectX G 向下，与 R565/R605/R619-M5 一致），环绕差分无接缝。"""
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5
    nx = -dx * strength
    ny = dy * strength
    nz = np.ones_like(nx, dtype=np.float32)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    rgb = np.stack([nx * inv, ny * inv, nz * inv], axis=-1)
    u8 = np.clip((rgb * 0.5 + 0.5) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    return Image.fromarray(u8, "RGB")


def resize_to_mean(rgb: np.ndarray, target_luma: float) -> np.ndarray:
    """按 Rec.601 亮度均值线性回标（逐通道同增益，不偏移色相）。"""
    lum = rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114
    gain = target_luma / max(1e-6, float(lum.mean()))
    return rgb * gain


def to_img(rgb: np.ndarray) -> Image.Image:
    """浮点 RGB 转 PIL（四舍五入并夹取 0~255）。"""
    return Image.fromarray(np.clip(rgb + 0.5, 0, 255).astype(np.uint8), "RGB")


def seam_ratio(arr: np.ndarray) -> list[float]:
    """接缝差/内部相邻差均值比（≈1 连续；>>1 有硬缝）；mode='L' 按灰度，RGB 按三通道。"""
    a = arr.astype(np.float32)
    if a.ndim == 2:
        a = a[..., None]
    lr = float(np.abs(a[:, 0] - a[:, -1]).mean()) / (float(np.abs(np.diff(a, axis=1)).mean()) + 1e-6)
    tb = float(np.abs(a[0, :] - a[-1, :]).mean()) / (float(np.abs(np.diff(a, axis=0)).mean()) + 1e-6)
    return [round(lr, 3), round(tb, 3)]


def grid_wrap_check(arr: np.ndarray, px: int, py: int) -> dict:
    """结构化网格材质的“真无缝”判据：环绕边界的相邻差 vs 内部同周期砖缝处的相邻差。

    背景：砖缝/龙骨/板缝故意压在贴图边界上时，raw seam 比值会因边界落在高梯度缝上而 >1，
    这是结构本身而非接缝；只要“环绕边界差 ≈ 内部同位置缝的相邻差”（ratio≈1）即证明周期连续。
    """
    a = np.asarray(arr, np.float32)
    if a.ndim == 2:
        a = a[..., None]
    out = {}

    def mean_diff(i: int, j: int, axis: int) -> float:
        x0 = np.take(a, i, axis=axis)
        x1 = np.take(a, j, axis=axis)
        return float(np.abs(x0 - x1).mean())

    for axis, period, label in ((1, px, "lr"), (0, py, "tb")):
        if not period or a.shape[axis] % period:
            continue
        n = a.shape[axis]
        wrap = mean_diff(0, n - 1, axis)
        mids = list(range(period, n, period))
        internal = [mean_diff(k, k - 1, axis) for k in mids]
        im = float(np.mean(internal)) if internal else 0.0
        out[label] = {"wrap_diff": round(wrap, 3), "internal_seam_diff": round(im, 3),
                      "ratio": round(wrap / (im + 1e-6), 3)}
    return out


def stats_of(img: Image.Image, path: Path | None = None, grid: tuple[int, int] | None = None) -> dict:
    """统计反照率/法线 VTF 的尺寸、格式、字节、亮度、接缝与 SHA256。"""
    rgb = img.convert("RGB")
    arr = np.asarray(rgb, np.float32)
    lum = arr @ LUMA
    rec = {
        "width": rgb.width, "height": rgb.height, "format": "BGR888",
        "bytes": int(path.stat().st_size) if path else None,
        "mips": int(max(rgb.width, rgb.height).bit_length() - 1) + 1,
        "luma_mean": round(float(lum.mean()), 2),
        "luma_std": round(float(lum.std()), 2),
        "luma_p5_p95": [round(float(np.percentile(lum, 5)), 2), round(float(np.percentile(lum, 95)), 2)],
        "rgb_mean": [round(float(arr[..., i].mean()), 2) for i in range(3)],
        "seam": seam_ratio(arr),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest() if path else None,
    }
    if grid:
        rec["grid_wrap"] = grid_wrap_check(arr, grid[0], grid[1])
    return rec


def normal_stats(img: Image.Image, path: Path | None = None, grid: tuple[int, int] | None = None) -> dict:
    """统法线贴图：偏差、XY 标准差、接缝比与 SHA256。"""
    arr = np.asarray(img.convert("RGB"), np.float32)
    rec = {
        "width": img.width, "height": img.height, "format": "BGR888(NORMAL)",
        "bytes": int(path.stat().st_size) if path else None,
        "rgb_mean": [round(float(arr[..., i].mean()), 2) for i in range(3)],
        "dev128": round(float(np.abs(arr - 128.0).mean()), 2),
        "xy_std": [round(float(arr[..., i].std()), 2) for i in range(2)],
        "seam": seam_ratio(arr),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest() if path else None,
    }
    if grid:
        rec["grid_wrap"] = grid_wrap_check(arr, grid[0], grid[1])
    return rec


# ---------------------------------------------------------------------------
# 1) window_glass：3×2 浅暖灰石漆窗框 + 深蓝灰玻璃（无斜带、周期无缝）
# ---------------------------------------------------------------------------
def make_window_glass(seed: int = 619601):
    """3 列×2 行窗格；浅暖灰框（总宽约 48px）倒角+暗缝，玻璃竖向天光渐变+极弱竖向云反射。"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    u = (x + 0.5) / S
    v = (y + 0.5) / S
    CU, CV = 3, 2
    pu, pv = u * CU, v * CV
    fu, fv = pu - np.floor(pu), pv - np.floor(pv)
    # 到最近窗格边界的像素距离（边界在窗格 0/1 处，天然周期）
    du = (0.5 - np.abs(fu - 0.5)) * (S / CU)
    dv = (0.5 - np.abs(fv - 0.5)) * (S / CV)
    dist = np.minimum(du, dv)
    HALF = 24.0  # 框半宽 px；3 列+2 行框面积占比约 22.1%，与旧版实测一致
    frame = 1.0 - smoothstep(HALF - 1.2, HALF + 1.2, dist)
    # 框内倒角亮唇 + 框/玻璃交界密封胶条暗线
    lip = np.exp(-0.5 * ((dist - (HALF - 3.0)) / 1.7) ** 2)
    gasket = np.exp(-0.5 * ((dist - HALF) / 1.35) ** 2)

    # ---- 玻璃：每格从上到下平滑变暗（竖向天光反射，无斜带） ----
    top = np.array([88, 103, 123], np.float32)
    bot = np.array([55, 68, 86], np.float32)
    t = fv[..., None]
    glass = top * (1.0 - t) + bot * t
    # 六块窗格各自固定微色差（打破机械重复，不随平铺变化）
    pane_id = (np.floor(pu).astype(int) + CU * np.floor(pv).astype(int)) % (CU * CV)
    pane_tint = np.array([0.985, 1.018, 0.972, 1.010, 0.992, 1.026], np.float32)[pane_id]
    glass *= pane_tint[..., None]
    # 竖向拉长的大尺度天光云反射（±8%，只沿竖向缓慢变化，高层平铺不出现斜纹/格纹）
    refl = np.clip(gauss_noise(seed + 1, sx=26.0, sy=170.0), -1.8, 1.8)
    glass *= (1.0 + 0.075 * refl)[..., None]
    # 玻璃微颗粒（极轻，避免塑料纯色）
    grain = gauss_noise(seed + 2, sx=0.9, sy=0.9)
    glass *= (1.0 + 0.016 * grain)[..., None]
    # 深色幕墙玻璃在窗框下方略偏冷，形成一点环境天光层次
    glass[..., 2] += 4.0 * (0.5 + 0.5 * t[..., 0])

    # ---- 窗框：浅暖灰喷涂铝/石材色，细颗粒 + 极轻竖向拉丝 + 轻微云斑 ----
    frame_col = np.array([162.0, 158.0, 151.0], np.float32)
    fg = np.clip(gauss_noise(seed + 3, sx=0.7, sy=55.0), -2.2, 2.2)
    fmacro = np.clip(fft_noise(seed + 4, beta=2.0, lo=1, hi=5), -2.0, 2.0)
    frame_rgb = frame_col[None, None, :] * (1.0 + 0.032 * fg + 0.028 * fmacro)[..., None]
    # 框内沿倒角亮边（受光）+ 外侧微暗
    frame_rgb *= (1.0 + 0.095 * lip)[..., None]
    frame_rgb *= (1.0 - 0.055 * smoothstep(HALF - 10.0, HALF - 2.0, dist))[..., None]

    # 玻璃靠框的柔和落影（让框有厚度，不脏）
    glass_shadow = 1.0 - 0.38 * (1.0 - smoothstep(HALF + 0.5, HALF + 10.0, dist))
    glass *= glass_shadow[..., None]

    # ---- 合成 ----
    fm = frame[..., None]
    alb = frame_rgb * fm + glass * (1.0 - fm)
    # 密封胶条暗线（压在框与玻璃交界）
    alb *= (1.0 - 0.52 * gasket)[..., None]
    # 轻微色调统一后回标
    alb = np.clip(resize_to_mean(alb, TARGET_LUMA["window_glass"]), 0, 255)
    # 极小抖动，压 8bit 渐变色带
    alb += rng.normal(0.0, 0.55, alb.shape).astype(np.float32)

    # ---- 周期高度场 → 法线：框高、玻璃低，倒角过渡，玻璃极微弱起伏 ----
    h_glass = 0.28 + 0.018 * gauss_noise(seed + 5, sx=5.0, sy=22.0) + 0.006 * grain
    h = h_glass * (1.0 - frame) + (0.62 + 0.010 * fg) * frame
    nrm = normal_map(h.astype(np.float32), strength=4.2)
    return to_img(alb), nrm


# ---------------------------------------------------------------------------
# 2) shop_glass：两开间周期橱窗玻璃（暖光货架剪影，无斜带/无白麻点/真无缝）
# ---------------------------------------------------------------------------
def make_shop_glass(seed: int = 619602):
    """1024 两开间橱窗：周期冷玻璃底+柔和竖向云反射+暖光内景/货架/瓶罐剪影+细竖梃上下横档。"""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    u = (xx + 0.5) / S
    v = (yy + 0.5) / S

    # ---- 玻璃底：周期余弦竖向亮度（v=0/1 连续），中上部映天偏亮、中下部深、底部由暖光接管 ----
    sky = 0.48 + 0.22 * np.cos(2.0 * np.pi * (v - 0.25))
    dark = np.array([27.0, 36.0, 48.0], np.float32)
    light = np.array([84.0, 101.0, 124.0], np.float32)
    alb = dark[None, None, :] + (light - dark)[None, None, :] * sky[..., None]
    # 竖向柔和云反射柱（只随 u 的周期低频 + 沿 v 非常缓的周期起伏；不产生斜带纹）
    col = gauss_noise(seed + 1, sx=55.0, sy=260.0)          # 竖向拉长，横向平滑
    col2 = gauss_noise(seed + 2, sx=12.0, sy=120.0)
    refl = np.clip(0.75 * col + 0.35 * col2, -1.8, 1.8)
    alb *= (1.0 + 0.115 * refl)[..., None]
    # 极轻玻璃内部微颗粒（mip 后基本只留细腻感，不会成白麻点）
    micro = gauss_noise(seed + 3, sx=1.1, sy=1.1)
    alb *= (1.0 + 0.012 * micro)[..., None]

    # ---- 暖光内景：每个开间（中心 u=0.25 / 0.75）下方透出室内暖光 + 两排细条形灯 ----
    bay_centers = (0.25, 0.75)
    glow = np.zeros((S, S), np.float32)
    tubes = np.zeros((S, S), np.float32)
    bay_mask_all = np.zeros((S, S), np.float32)
    for cx in bay_centers:
        du_b = np.abs(((u - cx + 0.5) % 1.0) - 0.5)  # 到开间中心横向距离
        bm = 1.0 - smoothstep(0.165, 0.225, du_b)     # 避开竖梃附近
        bay_mask_all = np.maximum(bay_mask_all, bm)
        gv = smoothstep(0.60, 0.73, v) * (1.0 - smoothstep(0.875, 0.955, v))
        glow += bm * gv
        # 室内顶灯：两条柔和的暖白横管（v≈0.705 / 0.752），开间内不顶到边
        for tv, th, tw in ((0.705, 0.0075, 0.075), (0.752, 0.0065, 0.060)):
            band = (1.0 - smoothstep(th * 0.45, th, np.abs(v - tv)))
            span = 1.0 - smoothstep(tw * 0.80, tw, du_b)
            tubes += band * span
    glow = np.clip(glow, 0.0, 1.0)
    tubes = np.clip(tubes, 0.0, 1.0)
    # 暖光色：琥珀/暖白，底部货架处更暖，上部灯光偏暖白
    warm_lo = np.array([172.0, 128.0, 76.0], np.float32)
    warm_hi = np.array([232.0, 204.0, 156.0], np.float32)
    t_up = np.clip((v - 0.60) / 0.30, 0.0, 1.0)[..., None]
    warm_col = warm_lo[None, None, :] * (0.55 + 0.45 * (1 - t_up)) + warm_hi[None, None, :] * (0.45 * t_up + 0.15)
    # 以暖色柔光叠加（screen 近似）
    add_glow = warm_col * (0.48 * glow + 0.52 * tubes)[..., None]
    alb = 255.0 - (255.0 - alb) * (255.0 - np.clip(add_glow, 0, 255)) / 255.0

    # ---- 货架与瓶罐剪影（用 PIL 画在透明层再合成，保证抗锯齿；每开间独立） ----
    sil = Image.new("L", (S, S), 0)
    sd = ImageDraw.Draw(sil, "L")
    shelves = (0.812, 0.864, 0.918)  # 货架横板位置（v）；主街橱窗可见上部约 0.488~0.847，顶层货架可见
    for ci, cx in enumerate(bay_centers):
        rng_bay = np.random.default_rng(seed + 100 + ci)
        for si, sv in enumerate(shelves):
            x0, x1 = (cx - 0.156) * S, (cx + 0.156) * S
            yb = sv * S
            # 横板 4px 厚，两端略收
            sd.rectangle([x0, yb - 2, x1, yb + 2], fill=205)
            # 板上物件：瓶/罐/盒/细长书脊，全部放在横板上方
            n_items = 13 + si
            xs = np.linspace(x0 + 8, x1 - 8, n_items)
            for xi in xs:
                xi = float(xi + rng_bay.uniform(-5, 5))
                kind = rng_bay.random()
                if kind < 0.52:      # 瓶/罐
                    w = rng_bay.uniform(5.0, 13.0)
                    h = rng_bay.uniform(26.0, 78.0)
                    sd.rounded_rectangle([xi - w / 2, yb - 3 - h, xi + w / 2, yb - 3], radius=min(3.0, w / 3), fill=175)
                    # 瓶颈/瓶盖
                    sd.rectangle([xi - w * 0.18, yb - 3 - h - 9, xi + w * 0.18, yb - 3 - h], fill=175)
                elif kind < 0.82:    # 盒/书
                    w = rng_bay.uniform(14.0, 30.0)
                    h = rng_bay.uniform(20.0, 58.0)
                    sd.rectangle([xi - w / 2, yb - 3 - h, xi + w / 2, yb - 3], fill=160)
                else:                # 小装饰摆件（矮宽花瓶/小盆栽剪影）
                    w = rng_bay.uniform(16.0, 24.0)
                    h = rng_bay.uniform(14.0, 24.0)
                    sd.rounded_rectangle([xi - w / 2, yb - 3 - h, xi + w / 2, yb - 3], radius=5, fill=180)
        # 顶部暗幕/窗帘盒（v≈0.47 下方一条柔和暗带，压住橱窗上沿）
    sil = sil.filter(ImageFilter.GaussianBlur(0.45))
    sil_a = np.asarray(sil, np.float32) / 255.0
    # 货架剪影颜色：暖调深棕黑（受背后暖光映衬），按 alpha 叠到暖光上
    sil_col = np.array([25.0, 22.0, 20.0], np.float32)
    alb = alb * (1.0 - sil_a[..., None] * 0.86) + sil_col[None, None, :] * (sil_a[..., None] * 0.86)

    # ---- 细窗棂：u=0/0.5 竖梃（宽 18px）+ v≈0.505 上横档 + v≈0.905 下槛（均周期居中） ----
    u2 = u * 2.0
    fu = u2 - np.floor(u2)
    d_u = np.minimum(fu, 1.0 - fu) * (S / 2.0)          # 到竖梃中心线的像素距离
    d_top = np.abs(v - 0.505) * S
    d_bot = np.abs((v - 0.905 + 0.5) % 1.0 - 0.5) * S
    mull = 1.0 - smoothstep(7.0, 9.0, d_u)                # 半宽 8px → 16px 竖梃
    rail_top = 1.0 - smoothstep(8.0, 10.0, d_top)         # 半宽 9px
    rail_bot = 1.0 - smoothstep(10.0, 12.5, d_bot)        # 半宽 11px 下槛
    bar = np.maximum(np.maximum(mull, rail_top), rail_bot)
    # 竖梃与横档交点略加厚/更暗的接头感
    joint = mull * np.maximum(rail_top, rail_bot)
    bar_col_base = np.array([24.0, 28.0, 34.0], np.float32)
    bg = np.clip(gauss_noise(seed + 6, sx=0.7, sy=60.0), -2.2, 2.2)
    bar_col = bar_col_base[None, None, :] * (1.0 + 0.10 * bg)[..., None]
    # 金属框受光细线（顶/左亮）
    hi = np.exp(-0.5 * (((d_u - 6.5) / 1.1) ** 2)) * mull
    hi = np.maximum(hi, np.exp(-0.5 * (((v - (0.505 - 7.0 / S)) * S) / 1.1) ** 2) * rail_top)
    hi = np.maximum(hi, np.exp(-0.5 * (((v - (0.905 - 10.0 / S)) * S) / 1.1) ** 2) * rail_bot)
    bar_col = bar_col + np.array([75.0, 84.0, 94.0], np.float32)[None, None, :] * hi[..., None]
    bar_col *= (1.0 - 0.35 * joint)[..., None]
    bm = bar[..., None]
    alb = alb * (1.0 - bm) + bar_col * bm
    # 框侧落在玻璃上的微暗边
    edge_shadow = np.clip(1.0 - 0.26 * (1.0 - smoothstep(9.0, 19.0, d_u)) * (1.0 - mull), 0.72, 1.0)
    alb *= edge_shadow[..., None]

    alb = np.clip(resize_to_mean(alb, TARGET_LUMA["shop_glass"]), 0, 255)
    alb += rng.normal(0.0, 0.45, alb.shape).astype(np.float32)
    return to_img(alb), None


# ---------------------------------------------------------------------------
# 3) floor_terrazzo：4×4 磨光水磨石地砖 + 细黄铜分隔条（周期反照率+法线）
# ---------------------------------------------------------------------------
def _stamp_chip(alb: np.ndarray, cx: int, cy: int, rx: float, ry: float, ang: float, color: np.ndarray) -> None:
    """在水磨石基质上盖一颗椭圆骨料（跨边界自动环绕），软边 1.2px 抗锯齿。"""
    R = int(max(rx, ry) + 3)
    ys = (np.arange(-R, R + 1) + cy) % S
    xs = (np.arange(-R, R + 1) + cx) % S
    yy, xx = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32)
    ca, sa = np.cos(ang), np.sin(ang)
    uu = xx * ca + yy * sa
    vv = -xx * sa + yy * ca
    d = np.sqrt((uu / max(rx, 0.5)) ** 2 + (vv / max(ry, 0.5)) ** 2)
    mask = 1.0 - smoothstep(0.86, 1.0, d)
    sub = alb[np.ix_(ys, xs)]
    sub[:] = sub * (1.0 - mask[..., None]) + color[None, None, :] * mask[..., None]
    # 【修复】np.ix_ 高级索引取到的是副本，必须写回 alb 才会真正落下骨料（v1 漏写导致地面无颗粒）
    alb[np.ix_(ys, xs)] = sub


def make_floor_terrazzo(seed: int = 619603):
    """4×4 砖（每片 256px，约 60cm）；密实三色骨料+细砂+黄铜细条+抛光软斑；法线全周期。"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    TILE = 256
    # 暖灰水泥基质色 + 大中尺度周期云斑
    base = np.array([148.0, 144.0, 136.0], np.float32)
    alb = np.ones((S, S, 3), np.float32) * base
    macro = np.clip(fft_noise(seed + 1, beta=2.2, lo=1, hi=8), -2.4, 2.4)
    mid = np.clip(fft_noise(seed + 2, beta=1.7, lo=8, hi=42), -2.4, 2.4)
    alb *= (1.0 + 0.030 * macro + 0.026 * mid)[..., None]
    # 每一块地砖 ±2.2% 色调差 + 轻微冷暖
    for ty in range(4):
        for tx in range(4):
            sl = alb[ty * TILE:(ty + 1) * TILE, tx * TILE:(tx + 1) * TILE]
            tint = 1.0 + rng.uniform(-0.024, 0.024)
            warm = np.array([1.0, rng.uniform(0.996, 1.004), rng.uniform(0.988, 1.002)], np.float32)
            sl *= tint * warm

    # 骨料碎粒（v2：v1 颗粒偏小在 320 预览像花岗岩；放大到 3~9px 长径、提高对比与覆盖率约 18%）
    specs = [
        ((64, 66, 70), 650, (3.2, 8.0)),
        ((229, 223, 209), 520, (2.8, 7.2)),
        ((158, 122, 88), 320, (2.8, 6.8)),
        ((112, 120, 124), 280, (2.6, 6.2)),
        # 细碎小骨料（填补大颗粒间隙，保留水磨石级配感）
        ((196, 190, 178), 520, (1.2, 2.8)),
        ((78, 82, 86), 380, (1.2, 2.6)),
    ]
    for col, n, r_range in specs:
        colv = np.array(col, np.float32)
        for _ in range(n):
            cx, cy = int(rng.integers(0, S)), int(rng.integers(0, S))
            r = float(rng.uniform(*r_range))
            e = float(rng.uniform(1.15, 2.15))
            rx, ry = r * e, r
            ang = float(rng.uniform(0, np.pi))
            c = colv * float(rng.uniform(0.93, 1.07))
            _stamp_chip(alb, cx, cy, rx, ry, ang, c)
    # 细碎砂粒（1~2px 亮点/暗点）
    sp_d = rng.random((S, S)) < 0.011
    alb[sp_d] *= 0.82
    sp_l = rng.random((S, S)) < 0.009
    alb[sp_l] = np.clip(alb[sp_l] * 1.15 + 12.0, 0, 255)
    # 基质细颗粒
    fine = gauss_noise(seed + 3, sx=0.9, sy=0.9)
    alb *= (1.0 + 0.022 * fine)[..., None]

    # 抛光云斑（磨亮/磨暗柔和斑）+ 极淡横向磨痕
    pol = np.clip(fft_noise(seed + 4, beta=2.0, lo=3, hi=16), -2.0, 2.0)
    alb *= (1.0 + 0.032 * pol)[..., None]
    sm = np.clip(gauss_noise(seed + 5, sx=95.0, sy=1.6), -2.0, 2.0)
    alb *= (1.0 + 0.014 * sm)[..., None]
    # 少量细划痕（低对比，周期环绕）
    for _ in range(10):
        cx0, cy0 = rng.uniform(0, S), rng.uniform(0, S)
        ang = rng.uniform(0, 6.283)
        L = int(rng.integers(40, 140))
        a = rng.uniform(0.035, 0.06)
        for t in range(L):
            xx_i = int(cx0 + np.cos(ang) * t) % S
            yy_i = int(cy0 + np.sin(ang) * t) % S
            alb[yy_i, xx_i] *= (1.0 + a * np.sin(np.pi * t / L) ** 0.7)

    # 砖缝：1px 阴影槽（d=0）+ 2px 细黄铜条（d=1，两侧各 1px）+ 微倒角（d=2）
    dx = np.minimum(x % TILE, TILE - (x % TILE))
    dy = np.minimum(y % TILE, TILE - (y % TILE))
    d = np.minimum(dx, dy)
    groove = (d == 0)
    brass = (d == 1)
    cham = (d == 2)
    # 柔和积灰/倒角过渡带（d=3..10）
    ao = np.clip(1.0 - (d - 2.0) / 8.0, 0.0, 1.0) ** 1.6 * (d > 2) * (d <= 10)
    alb *= (1.0 - 0.050 * ao)[..., None]
    # 阴影槽：暖黑
    alb[groove] = alb[groove] * 0.30 + np.array([22.0, 18.0, 14.0], np.float32) * 0.70
    # 黄铜条：古铜拉丝色（v2 降低饱和与亮度：旧橙色太抢戏），沿条方向细拉丝
    brass_col = np.array([146.0, 124.0, 82.0], np.float32)
    brass_tex = np.clip(gauss_noise(seed + 6, sx=20.0, sy=0.8), -2.0, 2.0)
    bc = brass_col[None, None, :] * (1.0 + 0.055 * brass_tex)[..., None]
    # 铜条靠槽侧略暗、外侧微亮，读成极细金属嵌条
    bc *= (1.0 + 0.05 * np.exp(-0.5 * ((d - 1.6) / 0.8) ** 2))[..., None]
    alb[brass] = bc[brass]
    alb[cham] *= 1.025

    # 轻微裂纹? 不加：酒店大堂以整洁抛光为主，避免“地面脏裂”抢戏（旧版裂纹被去掉）
    alb = np.clip(resize_to_mean(alb, TARGET_LUMA["floor_terrazzo"]), 0, 255)
    # 加极轻抖动防止 8bit 渐变色带
    alb += rng.normal(0.0, 0.42, alb.shape).astype(np.float32)

    # ---- 周期高度场：砖面平、阴影槽低、铜条略高于砖面、倒角微隆 ----
    h = np.full((S, S), 0.52, np.float32)
    h += 0.012 * fft_noise(seed + 7, beta=1.8, lo=3, hi=24) + 0.006 * fine
    h[groove] = 0.06
    h[brass] = 0.575
    h[cham] = 0.535
    nrm = normal_map(h, strength=2.4)
    return to_img(alb), nrm


# ---------------------------------------------------------------------------
# 4) wall_interior：2×2 浅暖灰微水泥大板墙（周期反照率+法线）
# ---------------------------------------------------------------------------
def make_wall_interior(seed: int = 619604):
    """浅暖灰微水泥大板（2×2，每块 512px≈1.3m）；细抹刀纹+板缝倒角；法线周期无 30× 硬缝。"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    WCOL, WROW = 512, 512
    base = np.array([198.0, 197.0, 192.0], np.float32)
    alb = np.ones((S, S, 3), np.float32) * base
    # 微水泥抹面（v2：降低横向抹刀线幅度，避免远看像拉丝金属/壁纸；以细腻云匀为主）
    macro = np.clip(fft_noise(seed + 1, beta=2.0, lo=1, hi=5), -2.5, 2.5)
    mid = np.clip(fft_noise(seed + 2, beta=1.6, lo=8, hi=46), -2.5, 2.5)
    trowel = np.clip(gauss_noise(seed + 3, sx=64.0, sy=1.3), -2.2, 2.2)
    fine = np.clip(gauss_noise(seed + 4, sx=0.85, sy=0.85), -2.4, 2.4)
    alb *= (1.0 + 0.022 * macro + 0.021 * mid + 0.0045 * trowel + 0.013 * fine)[..., None]
    # 每块板固定微色差（±1.1%）+ 左上略亮右下略暗（抹面自然倾斜）
    for r in range(2):
        for c in range(2):
            y0, x0 = r * WROW, c * WCOL
            sl = alb[y0:y0 + WROW, x0:x0 + WCOL]
            tint = 1.0 + rng.uniform(-0.011, 0.011)
            warm = np.array([1.0, rng.uniform(0.997, 1.002), rng.uniform(0.990, 0.999)], np.float32)
            gy = np.linspace(1.0, -1.0, WROW, dtype=np.float32)[:, None]
            gx = np.linspace(1.0, -1.0, WCOL, dtype=np.float32)[None, :]
            sl *= tint * warm * (1.0 + 0.012 * (0.5 * gx + 0.5 * gy))[..., None]
    # 极稀疏微孔（微水泥压光小气泡）
    pores = rng.random((S, S)) < 0.0012
    alb[pores] *= 0.80

    # 板缝：3px 暗槽（d=0,1 两侧）+ 倒角亮边（d=2）+ 柔落影（d=3..9）
    dx = np.minimum(x % WCOL, WCOL - (x % WCOL))
    dy = np.minimum(y % WROW, WROW - (y % WROW))
    d = np.minimum(dx, dy)
    groove = d <= 1
    cham = d == 2
    ao = np.clip(1.0 - (d - 2.0) / 7.0, 0.0, 1.0) ** 1.5 * (d > 2) * (d <= 9)
    alb *= (1.0 - 0.060 * ao)[..., None]
    alb[groove] *= 0.44
    alb[cham] *= 1.045
    # 缝内一点暖灰暗槽色，避免纯黑线
    alb[groove] = alb[groove] * 0.78 + np.array([74.0, 70.0, 64.0], np.float32) * 0.22

    alb = np.clip(resize_to_mean(alb, TARGET_LUMA["wall_interior"]), 0, 255)
    alb += rng.normal(0.0, 0.45, alb.shape).astype(np.float32)

    # 周期高度场：板面微起伏、缝低、倒角高
    h = 0.62 + 0.020 * mid + 0.012 * fine + 0.010 * trowel
    h[groove] = 0.14
    h[cham] = 0.80
    nrm = normal_map(h.astype(np.float32), strength=2.2)
    return to_img(alb), nrm


# ---------------------------------------------------------------------------
# 5) ceiling_tile：4×4 矿棉吸音板 + 白色 T 型明龙骨（周期反照率+法线）
# ---------------------------------------------------------------------------
def make_ceiling_tile(seed: int = 619605):
    """4×4 矿棉板（每片 256px）+ 7px T 龙骨居中压缝；细针孔/短纤维；均值对齐旧版 146.1。"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    TILE = 256
    # ---- 板面：冷白矿棉基调 × 纤维/针孔微结构（v2 压板面提龙骨对比，网格更清晰） ----
    panel_base = np.array([184.0, 188.0, 194.0], np.float32)
    panel = np.ones((S, S, 3), np.float32) * panel_base
    fine = np.clip(fft_noise(seed + 1, beta=0.35, lo=40), -2.5, 2.5)
    mid = np.clip(fft_noise(seed + 2, beta=1.8, lo=2, hi=18), -2.5, 2.5)
    panel *= (1.0 + 0.040 * fine + 0.014 * mid)[..., None]
    # 吸音针孔：1~2px 暗点（矿棉板特征，但控制对比不让远看发脏）
    holes = rng.random((S, S)) < 0.040
    panel[holes] *= 0.885
    holes2 = rng.random((S, S)) < 0.010
    panel[holes2] *= 0.80
    # 短纤维/矿棉绒（随机 3px 亮暗短线，方向以横向为主）
    for _ in range(2200):
        xx0 = int(rng.integers(0, S))
        yy0 = int(rng.integers(0, S))
        k = rng.random()
        if k < 0.72:
            panel[yy0, (xx0 + np.arange(3)) % S] *= 0.93
        else:
            panel[yy0, (xx0 + np.arange(3)) % S] *= 1.045
    # 每块板固定微色差 ±1.8% + 板内弓度（中心略暗/边略亮，极轻）
    dx = np.minimum(x % TILE, TILE - (x % TILE))
    dy = np.minimum(y % TILE, TILE - (y % TILE))
    fx = (x % TILE) / TILE
    fy = (y % TILE) / TILE
    sag = np.sin(np.pi * fx) * np.sin(np.pi * fy)     # 板中心 1、边缘 0
    for ty in range(4):
        for tx in range(4):
            sl = panel[ty * TILE:(ty + 1) * TILE, tx * TILE:(tx + 1) * TILE]
            tint = 1.0 + rng.uniform(-0.018, 0.018)
            warm = np.array([1.0, rng.uniform(0.997, 1.003), rng.uniform(0.988, 1.001)], np.float32)
            sl *= tint * warm
            sl *= (1.0 - 0.020 * sag[ty * TILE:(ty + 1) * TILE, tx * TILE:(tx + 1) * TILE])[..., None]
    # 一块板略暖（受潮/批次差，极淡，不做污渍团）
    panel[256:512, 512:768] *= np.array([0.985, 0.985, 0.98], np.float32)

    # ---- T 型明龙骨：中心线压在 256 倍数上，两侧共 7px（d<=3） ----
    d = np.minimum(dx, dy)
    bar = d <= 3
    groove_bar = d == 0
    edge_bar = d == 3
    # 龙骨对板面的落影（d=4..10 渐暗，给顶棚一点立体，不让板面平贴）
    sh_panel = np.clip(1.0 - (d - 3.0) / 7.0, 0.0, 1.0) ** 1.5 * (d > 3) * (d <= 10)
    panel *= (1.0 - 0.080 * sh_panel)[..., None]
    # 龙骨白漆：比板亮、微冷；拉丝/漆面细颗粒 + 中心凹槽 + 受光边（v2 提亮并加强受光边）
    bar_base = np.array([232.0, 235.0, 240.0], np.float32)
    bfine = np.clip(gauss_noise(seed + 3, sx=0.8, sy=35.0), -2.0, 2.0)
    bar_col = np.ones((S, S, 3), np.float32) * bar_base
    bar_col *= (1.0 + 0.018 * bfine)[..., None]
    bar_col[groove_bar] *= 0.84           # 龙骨中心细槽
    bar_col[edge_bar] *= 1.03             # 边缘受光
    # 复合
    alb = panel * (~bar)[..., None] + bar_col * bar[..., None]

    alb = np.clip(resize_to_mean(alb, TARGET_LUMA["ceiling_tile"]), 0, 255)
    alb += rng.normal(0.0, 0.42, alb.shape).astype(np.float32)

    # ---- 周期高度场：龙骨高、板面低并略下垂，中心槽浅凹 ----
    h_panel = 0.30 - 0.030 * sag + 0.018 * fine + 0.006 * mid
    h_bar = 0.92 + 0.006 * bfine
    h = np.where(bar, h_bar, h_panel).astype(np.float32)
    h[groove_bar] = 0.72
    nrm = normal_map(h, strength=1.55)
    return to_img(alb), nrm


# ---------------------------------------------------------------------------
# 6) tower_win_lit_cool：1024×2048 冷白夜景写字楼窗景（UnlitGeneric 自发光）
# ---------------------------------------------------------------------------
def make_tower_win_lit_cool(seed: int = 619606):
    """1024×2048 冷白夜景办公室：景深柔焦内景（天花线性灯+磨砂背墙+两排工位剪影）+ 清晰深色铝窗框。

    设计反思（v1→v2）：v1 把天花透视格栅线一路画到灭点，在窗景里变成“放射蛛网”，
    显示器轮廓也过硬，像剪贴画。v2 改为真实窗外看室内的摄影逻辑：
      - 室内的天花灯、磨砂隔断、工位/显示器/座椅都在焦外，统一做轻度柔焦+泛光；
      - 去掉一切汇聚到灭点的格栅线，只用近大远小的双列线性灯表达天花透视；
      - 深色铝合金窗框和横档保持锐利（镜头焦点在窗框/街道一侧），形成真实景深对比。
    """
    rng = np.random.default_rng(seed)
    W, H = 1024, 2048
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = (xx + 0.5) / W
    v = (yy + 0.5) / H

    # ---- 1) 基础室内光场：冷蓝暗部，中部背墙发出冷白光，底部地面压暗 ----
    prof = (0.10 + 0.52 * np.exp(-((v - 0.495) / 0.20) ** 2)
            + 0.18 * np.exp(-((v - 0.70) / 0.13) ** 2)
            + 0.05 * np.exp(-((v - 0.875) / 0.085) ** 2))
    dark = np.array([16.0, 25.0, 39.0], np.float32)
    bright = np.array([152.0, 184.0, 207.0], np.float32)
    content = dark[None, None, :] + (bright - dark)[None, None, :] * np.clip(prof, 0, 1.15)[..., None]
    # 墙面/柱位的柔和暗影（不做硬边，仅让背墙有左右明暗节奏）
    wall = (1.0 - 0.13 * np.exp(-((u - 0.22) / 0.09) ** 2)
            - 0.13 * np.exp(-((u - 0.78) / 0.09) ** 2)
            - 0.06 * np.exp(-((u - 0.50) / 0.05) ** 2))
    content *= wall[..., None]

    # ---- 2) 磨砂玻璃隔断背墙（焦外柔光带，给室内一点建筑纵深） ----
    back = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(back, "RGBA")
    bx0, bx1 = 0.055 * W, 0.945 * W
    by0, by1 = 0.430 * H, 0.610 * H
    bd.rectangle([bx0, by0, bx1, by1], fill=(128, 168, 196, 72))
    # 隔断上沿一条更亮的灯槽反光
    bd.rectangle([bx0, by0, bx1, by0 + 0.008 * H], fill=(196, 224, 240, 92))
    # 隔断竖框（磨砂玻璃分格，焦外成柔和暗条）
    for mx in (0.12, 0.26, 0.40, 0.60, 0.74, 0.88):
        bd.rectangle([mx * W - 4, by0, mx * W + 4, by1], fill=(34, 54, 74, 90))
    # 隔断中一条稍暗的横档
    bd.rectangle([bx0, 0.530 * H - 3, bx1, 0.530 * H + 3], fill=(34, 54, 74, 70))
    back = back.filter(ImageFilter.GaussianBlur(7.0))
    ba = np.asarray(back, np.float32)
    aa = ba[..., 3:4] / 255.0
    content = content * (1.0 - aa) + ba[..., :3] * aa

    # ---- 3) 天花线性灯：双列×四排，近大远小向天花深处收拢（不画格栅线） ----
    emis = Image.new("L", (W, H), 0)
    ed = ImageDraw.Draw(emis, "L")
    V_H = 0.50                                     # 天花/背墙交界（视觉地平线）
    for fv in (0.170, 0.295, 0.352, 0.414):        # 四排灯：最上排在横档上方高窗，后三排在下部主窗
        d = (V_H - fv) / (V_H - 0.012)             # 0（近地平线）~1（最近）
        y_c = fv * H
        half_w = (0.050 + 0.062 * d) * W
        half_h = max(3.0, (0.0028 + 0.0042 * d) * H)
        cx_off = (0.132 + 0.156 * d) * W
        for sign in (-1.0, 1.0):
            cx = 0.5 * W + sign * cx_off
            widen = 0.08 * half_w
            ed.polygon([(cx - half_w - widen, y_c - half_h), (cx + half_w + widen, y_c - half_h),
                        (cx + half_w, y_c + half_h), (cx - half_w, y_c + half_h)], fill=255)
    emis_core = np.asarray(emis, np.float32) / 255.0
    emis_blur_s = np.asarray(emis.filter(ImageFilter.GaussianBlur(11)), np.float32) / 255.0
    emis_blur_l = np.asarray(emis.filter(ImageFilter.GaussianBlur(58)), np.float32) / 255.0
    lamp_core = emis_core[..., None] * np.array([236.0, 246.0, 253.0], np.float32)
    lamp_bloom = emis_blur_s[..., None] * np.array([145.0, 184.0, 212.0], np.float32) * 0.70
    lamp_halo = emis_blur_l[..., None] * np.array([80.0, 126.0, 162.0], np.float32) * 0.62
    content = 255.0 - (255.0 - content) * (255.0 - np.clip(lamp_bloom + lamp_halo, 0, 255)) / 255.0
    content = np.clip(content + lamp_core * 0.90, 0, 255)

    # ---- 4) 两排工位剪影（焦外柔焦：整层画完统一高斯模糊，轮廓不锐利） ----
    office = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(office, "RGBA")
    navy = (15, 24, 37, 228)
    navy2 = (21, 34, 50, 218)
    edge_hi = (82, 112, 140, 115)

    def draw_row(y_desk: float, mon_w: float, mon_h: float, n: int, x_margin: float,
                 desk_h: float, chair_w: float, chair_h: float, seed_tag: int) -> None:
        """一排工位：桌面+显示器+支架+座椅背影，位置/开关屏带固定小随机，防机械整齐。"""
        r_local = np.random.default_rng(seed + seed_tag)
        dr.rectangle([x_margin * W, y_desk, (1 - x_margin) * W, y_desk + desk_h], fill=navy2)
        dr.rectangle([x_margin * W, y_desk, (1 - x_margin) * W, y_desk + max(2.0, desk_h * 0.16)], fill=edge_hi)
        span = (1 - 2 * x_margin) * W
        for i in range(n):
            cx = x_margin * W + span * (i + 0.5) / n + r_local.uniform(-0.012, 0.012) * W
            dy_off = r_local.uniform(-0.004, 0.004) * H
            y_top = y_desk - mon_h - max(3.0, mon_w * 0.06) + dy_off
            dr.rounded_rectangle([cx - mon_w / 2, y_top, cx + mon_w / 2, y_top + mon_h],
                                 radius=max(2.0, mon_w * 0.055), fill=navy)
            # 屏幕：约 2/3 亮着（冷蓝低亮）+ 一条更亮的上沿反光；其余息屏为暗面
            if i % 3 != 1:
                inset = max(3.0, mon_w * 0.065)
                scr = (44 + int(r_local.uniform(-6, 8)), 76 + int(r_local.uniform(-8, 8)), 102, 205)
                dr.rounded_rectangle([cx - mon_w / 2 + inset, y_top + inset, cx + mon_w / 2 - inset,
                                      y_top + mon_h - inset], radius=max(1.5, mon_w * 0.03), fill=scr)
                dr.rectangle([cx - mon_w / 2 + inset, y_top + inset, cx + mon_w / 2 - inset,
                              y_top + inset + max(2.0, mon_h * 0.13)], fill=(96, 134, 160, 200))
            # 支架+底座
            dr.rectangle([cx - mon_w * 0.055, y_top + mon_h, cx + mon_w * 0.055, y_desk], fill=navy)
            dr.rectangle([cx - mon_w * 0.20, y_desk - max(3.0, mon_w * 0.035), cx + mon_w * 0.20, y_desk],
                         fill=navy)
            # 键盘条
            dr.rectangle([cx - mon_w * 0.35, y_desk - max(2.0, mon_w * 0.025), cx + mon_w * 0.35, y_desk],
                         fill=(46, 66, 86, 185))
            # 座椅背影（错落：有的正对、有的偏左/右并略矮）
            cw = chair_w * (0.94 if i % 2 == 0 else 0.82)
            ch = chair_h * (1.0 if i % 2 == 0 else 0.88)
            cx2 = cx + mon_w * (0.10 if i % 2 == 0 else -0.10)
            y_chair = y_desk + desk_h * 0.30
            dr.rounded_rectangle([cx2 - cw / 2, y_chair, cx2 + cw / 2, y_chair + ch],
                                 radius=cw * 0.32, fill=navy)
            dr.arc([cx2 - cw / 2, y_chair, cx2 + cw / 2, y_chair + ch], start=165, end=235,
                   fill=(64, 92, 118, 90), width=max(2, int(mon_w * 0.025)))

    # 远排：桌面 v≈0.642，6 台小显示器（半身在磨砂背墙亮光前，读成远景剪影）
    draw_row(0.642 * H, 64.0, 44.0, 6, 0.115, 18.0, 60.0, 62.0, 11)
    # 过道/远排桌下暗带（让两排有呼吸）
    dr.rectangle([0.09 * W, 0.690 * H, 0.91 * W, 0.690 * H + 3], fill=(34, 52, 72, 80))
    # 近排：桌面 v≈0.792，4 台大显示器 + 较大座椅背影
    draw_row(0.792 * H, 122.0, 80.0, 4, 0.075, 28.0, 122.0, 118.0, 23)
    # 近排桌面下沿受光细线
    dr.rectangle([0.075 * W, 0.792 * H + 28, 0.925 * W, 0.792 * H + 31], fill=(70, 98, 124, 105))
    # 整层焦外柔焦（模拟镜头焦点在窗框/街道）
    office = office.filter(ImageFilter.GaussianBlur(1.7))
    oa = np.asarray(office, np.float32)
    oa_a = oa[..., 3:4] / 255.0
    content = content * (1.0 - oa_a) + oa[..., :3] * oa_a

    # ---- 5) 抛光地面上的冷色灯光倒影（模糊竖条，底部渐隐） ----
    refl = Image.new("L", (W, H), 0)
    rd = ImageDraw.Draw(refl, "L")
    for sign in (-1.0, 1.0):
        for d in (0.16, 0.30):
            cx = 0.5 * W + sign * (0.132 + 0.156 * d) * W
            rd.rectangle([cx - 24, 0.855 * H, cx + 24, 0.985 * H], fill=118)
    refl_a = np.asarray(refl.filter(ImageFilter.GaussianBlur(26)), np.float32) / 255.0
    refl_a *= smoothstep(0.80, 0.865, v) * (1.0 - smoothstep(0.955, 0.995, v))
    content = 255.0 - (255.0 - content) * (255.0 - np.clip(
        refl_a[..., None] * np.array([96.0, 136.0, 164.0], np.float32), 0, 255)) / 255.0

    # 室内整体做极轻镜头柔焦（0.65px，只作用在内景；后面窗框单独锐利叠加）
    content = np.asarray(to_img(content).filter(ImageFilter.GaussianBlur(0.65)), np.float32)

    # ---- 6) 玻璃表面极轻竖向天光反光（无斜带） ----
    sheen = 0.095 * np.exp(-((u - 0.17) / 0.20) ** 2) * np.exp(-((v - 0.40) / 0.26) ** 2)
    content = 255.0 - (255.0 - content) * (255.0 - np.clip(
        sheen[..., None] * np.array([116.0, 146.0, 172.0], np.float32), 0, 255)) / 255.0

    # ---- 7) 窗框内侧落影 + 深色铝合金窗框/横档（清晰锐利，带细倒角亮边） ----
    bd_px = 24.0
    TY0, TY1 = int(0.272 * H), int(0.272 * H) + 24
    edge = np.minimum(np.minimum(xx - bd_px, W - bd_px - 1 - xx), np.minimum(yy - bd_px, H - bd_px - 1 - yy))
    content *= (1.0 - 0.48 * np.exp(-np.clip(edge, 0, None) / 11.0))[..., None]
    after = np.clip(yy - TY1, 0, None)
    content *= (1.0 - 0.32 * (yy >= TY1) * np.exp(-after / 16.0))[..., None]

    frame_img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(frame_img, "RGBA")
    col = (21, 27, 36, 255)
    bi = int(bd_px)
    fd.rectangle([0, 0, W, bi], fill=col)
    fd.rectangle([0, H - bi, W, H], fill=col)
    fd.rectangle([0, 0, bi, H], fill=col)
    fd.rectangle([W - bi, 0, W, H], fill=col)
    fd.rectangle([0, TY0, W, TY1], fill=col)
    # 框内缘受光倒角（上/左亮，右/下暗）
    fd.line([(bi, bi), (W - bi, bi)], fill=(66, 83, 102, 215), width=2)
    fd.line([(bi, bi), (bi, H - bi)], fill=(66, 83, 102, 215), width=2)
    fd.line([(bi, TY0), (W - bi, TY0)], fill=(76, 95, 116, 225), width=2)
    fd.line([(W - bi - 1, 0), (W - bi - 1, H)], fill=(8, 11, 16, 255), width=2)
    fd.line([(0, TY1 - 1), (W, TY1 - 1)], fill=(8, 11, 16, 255), width=2)
    # 横档下沿一点冷色环境反光，让横档不是死黑
    fd.line([(bi, TY1 - 2), (W - bi, TY1 - 2)], fill=(38, 50, 64, 180), width=1)
    fa = np.asarray(frame_img, np.float32)
    fa_a = fa[..., 3:4] / 255.0
    content = content * (1.0 - fa_a) + fa[..., :3] * fa_a

    # ---- 8) 回标亮度 + 细噪点防止色带 ----
    # 灯芯接近 255 会被 clip 吃掉均值，需迭代回标 3 次，让最终 uint8 均值贴近旧版 111.6
    for _ in range(3):
        content = np.clip(content, 0, 255)
        content = resize_to_mean(content, TARGET_LUMA["tower_win_lit_cool"])
    content = np.clip(content, 0, 255)
    content += rng.normal(0.0, 0.72, content.shape).astype(np.float32)
    return to_img(content), None


# ---------------------------------------------------------------------------
# VMT 中文说明（保留现有全部键值，不改参数、不新增 envmap）
# ---------------------------------------------------------------------------
VMT_COMMENTS = {
    "window_glass": "// 【R619-M6】3×2 浅暖灰石漆窗框+深蓝灰玻璃：框倒角/密封胶条+玻璃竖向天光微反射（去斜向烘焙带，反照率+法线均周期无缝）",
    "shop_glass": "// 【R619-M6】两开间临街橱窗：周期冷玻璃底+竖向云反射+暖光内景/货架瓶罐剪影+细竖梃横档（去斜带与白麻点，四方无缝；均值 69.9 对齐旧版）",
    "floor_terrazzo": "// 【R619-M6】4×4 磨光水磨石地砖：三色骨料+细砂+细黄铜分隔条+抛光软斑（均值 127 对齐旧版；法线改全周期无缝，修旧 80× 硬缝）",
    "wall_interior": "// 【R619-M6】2×2 浅暖灰微水泥大板墙：细抹刀纹+板缝倒角（均值 189.5 对齐旧版；法线改全周期无缝，修旧 30× 硬缝）",
    "ceiling_tile": "// 【R619-M6】4×4 冷白矿棉吸音板+7px T 型明龙骨：细针孔/短纤维+柔和落影（均值 146.1 对齐旧版；反照率/法线全周期无缝）",
    "tower_win_lit_cool": "// 【R619-M6】1024×2048 冷白夜景写字楼窗景（UnlitGeneric）：透视天花+两列四排线性灯+两排工位/显示器/座椅剪影+深色铝框横档",
}


def build_vmt(name: str, old_text: str) -> str:
    """在旧 VMT 的开头大括号后插入一行中文注释；保留全部原始键与缩进。"""
    lines = old_text.replace("\r\n", "\n").split("\n")
    # 去掉旧注释行（// 开头），避免轮次累加
    lines = [ln for ln in lines if not ln.lstrip().startswith("//")]
    out = []
    inserted = False
    for ln in lines:
        out.append(ln)
        if not inserted and ln.strip() == "{":
            out.append("\t" + VMT_COMMENTS[name])
            inserted = True
    return "\n".join(out).rstrip() + "\n"


# ---------------------------------------------------------------------------
# 预览与统计
# ---------------------------------------------------------------------------
BUILDERS = {
    "window_glass": make_window_glass,
    "shop_glass": make_shop_glass,
    "floor_terrazzo": make_floor_terrazzo,
    "wall_interior": make_wall_interior,
    "ceiling_tile": make_ceiling_tile,
    "tower_win_lit_cool": make_tower_win_lit_cool,
}
ORDER = ["window_glass", "shop_glass", "tower_win_lit_cool", "floor_terrazzo", "wall_interior", "ceiling_tile"]
NORMAL_NAMES = {"window_glass": "window_glass_n", "floor_terrazzo": "floor_terrazzo_n",
                "wall_interior": "wall_interior_n", "ceiling_tile": "ceiling_tile_n"}
# 结构化网格的周期接缝验证（px）；window_glass 窗框边界是 3 等分非 2 的幂，只用 raw seam 观察
GRID_CHECK = {"floor_terrazzo": (256, 256), "wall_interior": (512, 512), "ceiling_tile": (256, 256)}


def fit_square(img: Image.Image, cell: int) -> Image.Image:
    """按比例缩放到 cell×cell 深灰底（1220×... 竖图保留完整构图不拉伸）。"""
    im = img.convert("RGB")
    scale = min(cell / im.width, cell / im.height)
    nw, nh = max(1, int(im.width * scale)), max(1, int(im.height * scale))
    th = im.resize((nw, nh), Image.LANCZOS)
    bg = Image.new("RGB", (cell, cell), (26, 26, 28))
    bg.paste(th, ((cell - nw) // 2, (cell - nh) // 2))
    return bg


def make_preview_sheet(items: list[tuple[str, Image.Image]], out_path: Path, cols: int = 3,
                       cell: int = 420, labels: list[str] | None = None) -> None:
    """生成带名称标签的拼板；items 为 (key, PIL)。"""
    if not items:
        return
    pad, lh = 8, 26
    rows = (len(items) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (cell + pad) + pad, rows * (cell + lh + pad) + pad), (22, 22, 24))
    dr = ImageDraw.Draw(sheet)
    for i, (nm, im) in enumerate(items):
        x = pad + (i % cols) * (cell + pad)
        y = pad + (i // cols) * (cell + lh + pad)
        sheet.paste(fit_square(im, cell), (x, y))
        dr.text((x + 3, y + cell + 4), labels[i] if labels else nm, fill=(238, 238, 238))
    sheet.save(out_path, quality=93)


def make_compare_sheet(after_imgs: dict[str, Image.Image], normals: dict[str, Image.Image], out_path: Path) -> None:
    """三列对比：旧反照率 | 新反照率 | 新法线（或缺省）；六行对应六材质。"""
    cols, cell, pad, lh = 3, 320, 8, 24
    sheet = Image.new("RGB", (cols * (cell + pad) + pad, len(ORDER) * (cell + lh + pad) + pad), (22, 22, 24))
    dr = ImageDraw.Draw(sheet)
    for r, nm in enumerate(ORDER):
        old_p = REPO_MAT / f"{nm}.vtf"
        # 旧图从备份读（运行后 repo 已被覆盖，所以优先备份目录）
        bak = Path(r"D:\L4D2_Work\_r619_city_mat\backup_m6_old") / f"{nm}.vtf"
        if bak.exists():
            old_p = bak
        old_img = None
        try:
            sys.path.insert(0, r"D:\L4D2_Work\_r619_city_mat")
            from audit_m6_inputs import decode as _decode
            old_img, _, _ = _decode(old_p)
        except Exception as exc:  # 诊断脚本不可用时跳旧图，不影响生成
            print("WARN old decode", nm, exc)
        row_imgs = [(nm + "_old", old_img), (nm + "_new", after_imgs.get(nm)), (nm + "_N", normals.get(nm))]
        for c, (label, im) in enumerate(row_imgs):
            x = pad + c * (cell + pad)
            y = pad + r * (cell + lh + pad)
            if im is not None:
                sheet.paste(fit_square(im, cell), (x, y))
            dr.text((x + 3, y + cell + 4), label, fill=(238, 238, 238))
    sheet.save(out_path, quality=92)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="只生成某个材质（逗号分隔可多个）")
    ap.add_argument("--out", default="", help="输出目录（默认写 repo materials/coord2map）")
    ap.add_argument("--no-deploy", action="store_true", help="不镜像到游戏 loose")
    ap.add_argument("--no-final-stats", action="store_true", help="试生成：不写 repo/reports 的定版统计与对比图")
    args = ap.parse_args()

    only = [s.strip() for s in args.only.split(",") if s.strip()]
    names = [n for n in ORDER if (not only or n in only)]
    out_dir = Path(args.out) if args.out else REPO_MAT
    out_dir.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    staging = out_dir != REPO_MAT

    # 旧版统计（若存在）用于对照
    before = {}
    if BEFORE_STATS.exists():
        try:
            before = json.loads(BEFORE_STATS.read_text(encoding="utf-8")).get("materials", {})
        except Exception:
            before = {}

    results = {}
    after_imgs: dict[str, Image.Image] = {}
    normals: dict[str, Image.Image] = {}
    for name in names:
        print(f"[GEN] {name} ...", flush=True)
        alb_img, nrm_img = BUILDERS[name]()
        # 写反照率 VTF（BGR888 + 全 mip）
        alb_path = out_dir / f"{name}.vtf"
        write_vtf(alb_path, alb_img, normal=False)
        rec = {"after": stats_of(alb_img, alb_path, grid=GRID_CHECK.get(name))}
        if nrm_img is not None:
            nname = NORMAL_NAMES[name]
            nrm_path = out_dir / f"{nname}.vtf"
            write_vtf(nrm_path, nrm_img, normal=True)
            rec["normal_after"] = normal_stats(nrm_img, nrm_path, grid=GRID_CHECK.get(name))
            rec["normal_file"] = f"{nname}.vtf"
            normals[name] = nrm_img
        else:
            rec.pop("normal_after", None)
        # VMT：以旧版（备份优先，避免二次运行读到自己写的新文件）为基准插入注释
        bak_vmt = Path(r"D:\L4D2_Work\_r619_city_mat\backup_m6_old") / f"{name}.vmt"
        base_vmt = bak_vmt if bak_vmt.exists() else (REPO_MAT / f"{name}.vmt")
        old_vmt_text = base_vmt.read_text(encoding="utf-8")
        new_vmt = build_vmt(name, old_vmt_text)
        (out_dir / f"{name}.vmt").write_text(new_vmt, encoding="utf-8")
        rec["vmt_after_sha256"] = hashlib.sha256(new_vmt.encode("utf-8")).hexdigest()
        if name in before:
            rec["before"] = {k: before[name].get(k) for k in
                             ("width", "height", "format", "bytes", "luma_mean", "luma_std",
                              "luma_p5_p95", "rgb_mean", "seam", "normal") if k in before[name]}
        results[name] = rec
        after_imgs[name] = alb_img
        if nrm_img is not None:
            pass
        print(f"  albedo {alb_img.size} luma={rec['after']['luma_mean']} seam={rec['after']['seam']} bytes={rec['after']['bytes']}", flush=True)
        if "grid_wrap" in rec["after"]:
            print(f"    grid_wrap={rec['after']['grid_wrap']}", flush=True)
        if nrm_img is not None:
            nn = rec["normal_after"]
            print(f"  normal {nrm_img.size} dev128={nn['dev128']} xy_std={nn['xy_std']} seam={nn['seam']} bytes={nn['bytes']}", flush=True)
            if "grid_wrap" in nn:
                print(f"    grid_wrap={nn['grid_wrap']}", flush=True)

    # 预览拼板（只含本次生成过的材质；全量运行时才是完整版）
    if all(n in after_imgs for n in ORDER):
        make_preview_sheet([(n, after_imgs[n]) for n in ORDER], WORK / "after_albedo_sheet.jpg", cols=3, cell=420)
        norm_items = [(n, normals[n]) for n in ORDER if n in normals]
        make_preview_sheet(norm_items, WORK / "after_normal_sheet.jpg", cols=2, cell=440)
        make_compare_sheet(after_imgs, normals, WORK / "compare_all.jpg")
        # repo 交付对比图（PNG）
        FIGURES.mkdir(parents=True, exist_ok=True)
        make_preview_sheet([(n, after_imgs[n]) for n in ORDER], FIGURES / "r619_city_interior_after.png", cols=3, cell=320)
        # before 图：从备份读旧 VTF
        try:
            sys.path.insert(0, r"D:\L4D2_Work\_r619_city_mat")
            from audit_m6_inputs import decode as _decode
            old_items = []
            for n in ORDER:
                bak = Path(r"D:\L4D2_Work\_r619_city_mat\backup_m6_old") / f"{n}.vtf"
                im, _, _ = _decode(bak)
                old_items.append((n, im))
            make_preview_sheet(old_items, FIGURES / "r619_city_interior_before.png", cols=3, cell=320)
        except Exception as exc:
            print("WARN before figure:", exc)

    # 定版统计：只有写 repo 且未指定 --no-final-stats 时写入 reports
    if not staging and not args.no_final_stats:
        # 合并既有完整统计，支持 --only 局部补跑
        final_path = REPORTS / "r619_city_interior_stats.json"
        all_res = {}
        if final_path.exists():
            try:
                all_res = json.loads(final_path.read_text(encoding="utf-8")).get("materials", {})
            except Exception:
                all_res = {}
        all_res.update(results)
        payload = {
            "round": "R619-M6",
            "generated_by": "tool/make_r619_city_interior.py",
            "materials": {n: all_res[n] for n in ORDER if n in all_res},
            "notes": "Luma 均按 Rec.601 回标旧版实测均值；法线 DirectX G 向下、BGR888(NORMAL)；接缝比=边界差/内部相邻差均值，周期无缝应≈1。",
        }
        final_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[STATS] {final_path}")
    else:
        (WORK / "staging_stats.json").write_text(json.dumps({"materials": results}, ensure_ascii=False, indent=2), encoding="utf-8")

    # 部署到游戏 loose（仅在定版写 repo 且未 --no-deploy 时）
    deployed = 0
    if not staging and not args.no_deploy:
        GAME_MAT.mkdir(parents=True, exist_ok=True)
        for name in names:
            for fn in [f"{name}.vmt", f"{name}.vtf"] + ([f"{NORMAL_NAMES[name]}.vtf"] if name in NORMAL_NAMES else []):
                shutil.copy2(out_dir / fn, GAME_MAT / fn)
                deployed += 1
        print(f"[DEPLOY] {deployed} files -> {GAME_MAT}")
    elif staging:
        print(f"[STAGING] {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())