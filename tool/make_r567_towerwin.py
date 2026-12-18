# -*- coding: utf-8 -*-
"""
R567 第四批·塔楼外立面窗单元材质生成器（主代理亲自版）
=====================================================================
背景：T1 观景塔外墙 4 面目前是整块素混凝土（0 扇窗），与设计文档 H3.2「密窗格」
（开间 96u / 窗 48×72~96u / 层高 144u）和 H5.3「夜窗灯」都不符——这是外立面
最大的一处不真实。几何侧由 city_tower.mjs 的「窗格浮雕层」用 func_detail 贴面实现：
  · 每扇窗 = 1 把 detail 刷子（48u 宽 × 96u 高 × 2u 厚，凸出墙面 2u）；
  · 贴图 uv = 0.09375（512×1024 px 正好铺 48u×96u，1 贴图 = 1 窗单元）；
  · 5 个变体按权重轮换：暗玻璃 / 半拉百叶 / 暖光 / 冷光 / 破窗。
本脚本产出这 5 组 512×1024 的窗单元贴图（含铝框、玻璃反光、污渍、室内剪影），
写 VTF(BGR888，未压缩，同 R565 口径) + VMT，并镜像到游戏目录。

命名：
  tower_win_dark      LightmappedGeneric：深灰铝框 + 暗蓝灰玻璃（天空渐变反光 + 斜向光带 + 污渍）
  tower_win_blind     LightmappedGeneric：同上，主窗半拉威尼斯百叶（米灰叶片，自外受光）
  tower_win_lit       UnlitGeneric：暖光办公窗（吊顶灯带 + 隔断/显示器剪影）
  tower_win_lit_cool  UnlitGeneric：冷白荧光灯窗（双灯管 + 工位剪影）
  tower_win_broken    LightmappedGeneric：破窗（四角残片 + 放射裂纹 + 全黑室内）

坐标口径：贴图第 0 行 = 窗顶，最后一行 = 窗台（与游戏内朝向一致；已用 b5 外墙
流挂线向下实拍证实现有 UV 管线是正向显示）。

产出目录：D:\\L4D2_Work\\_r567_towerwin
"""
import os
import sys
import hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

out_dir = r"D:\L4D2_Work\_r567_towerwin"
REPO_MAT = r"D:\L4D2_Work\repo\materials\coord2map"
GAME_MAT = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map"

W, H = 512, 1024
# 窗框几何（像素）：左右框 18px≈1.7u、上框 20px、窗台 26px、中横档 12px（上亮子 + 主窗）
FL, FR, FT, FB = 18, 18, 20, 26
TR0, TR1 = 292, 304
# 两块玻璃区域（左, 上, 右, 下），右下为开区间
PANE_TOP = (FL, FT, W - FR, TR0)
PANE_MAIN = (FL, TR1, W - FR, H - FB)

LUMA = np.array([0.299, 0.587, 0.114], np.float32)


def smooth_noise_1d(n, rng, sigma=2.0):
    """一维高斯平滑噪声（均值为 0，幅值 ~±1）"""
    x = rng.standard_normal(n).astype(np.float32)
    F = np.fft.rfft(x)
    k = np.fft.rfftfreq(n)
    F *= np.exp(-2.0 * (np.pi * sigma * k) ** 2)
    y = np.fft.irfft(F, n).astype(np.float32)
    return y / max(float(y.std()), 1e-6)


def blur2d(a, r):
    """PIL 高斯模糊（对 float 单通道）"""
    lo, hi = float(a.min()), float(a.max())
    if hi - lo < 1e-9:
        return a.copy()
    u = ((a - lo) / (hi - lo) * 255).astype(np.uint8)
    im = Image.fromarray(u, "L").filter(ImageFilter.GaussianBlur(r))
    return np.asarray(im, np.float32) / 255.0 * (hi - lo) + lo


def lerp(a, b, t):
    return a + (b - a) * t


def col(*rgb):
    return np.array(rgb, np.float32)


def vgrad(y0, y1, stops):
    """垂直渐变色带：stops = [(t, (r,g,b)), ...]，返回 (y1-y0, 3) 数组"""
    ts = np.array([s[0] for s in stops], np.float32)
    cs = np.array([s[1] for s in stops], np.float32)
    hh = y1 - y0
    yy = (np.arange(hh, dtype=np.float32) + 0.5) / hh
    out = np.zeros((hh, 3), np.float32)
    for c in range(3):
        out[:, c] = np.interp(yy, ts, cs[:, c])
    return out


def yy_xx():
    return np.mgrid[0:H, 0:W].astype(np.float32)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0 + 1e-9), 0, 1)
    return t * t * (3 - 2 * t)


# ─────────────────────────── 玻璃底：暗窗 ───────────────────────────

def glass_dark_base(rng):
    """暗玻璃整幅：天空渐变 + 斜向反光带 + 竖向软反光 + 底部积灰 + 水痕 + 颗粒"""
    arr = np.zeros((H, W, 3), np.float32)
    g = vgrad(0, H, [(0.0, (100, 114, 130)), (0.29, (72, 84, 98)),
                     (0.68, (46, 56, 66)), (1.0, (27, 33, 39))])
    arr[:] = g[:, None, :]
    yy, xx = yy_xx()
    # 斜向反光带（像对面楼/天空的亮带）
    t = xx * 0.60 + yy * 0.80
    for c0, wd, a in ((430, 70, 0.110), (760, 120, 0.070), (1120, 60, 0.050)):
        band = np.exp(-((t - c0) / wd) ** 2)
        arr += band[..., None] * col(138, 158, 180) * a * 2.0
    # 竖向软反光（玻璃列状映像）
    ns = smooth_noise_1d(W, rng, 26.0)
    arr *= (1.0 + 0.07 * ns[None, :, None])
    # 底部积灰/污渍（暖灰褐色，自下往上淡出）
    y0 = int(PANE_MAIN[3] - 190)
    gy = np.clip((yy - y0) / 190.0, 0, 1) ** 1.7
    grime = gy * (0.55 + 0.45 * np.clip(smooth_noise_1d(W, rng, 30.0)[None, :] * 0.5 + 0.5, 0, 1))
    arr = arr * (1 - 0.34 * grime[..., None]) + col(70, 62, 50) * (0.34 * grime[..., None])
    # 四角污渍（更重）
    for cx, cy in ((PANE_MAIN[0], PANE_MAIN[3]), (PANE_MAIN[2], PANE_MAIN[3])):
        d = np.sqrt(((xx - cx) / 150.0) ** 2 + ((yy - cy) / 210.0) ** 2)
        m = np.exp(-d * d * 1.8) * 0.30
        arr = arr * (1 - m[..., None]) + col(56, 50, 42) * m[..., None]
    # 顶部水痕：细竖条自玻璃上沿向下流
    for _ in range(16):
        sx = int(rng.integers(PANE_MAIN[0] + 6, PANE_MAIN[2] - 6))
        sw = int(rng.integers(2, 5))
        sl = int(rng.integers(40, 210))
        y_start = PANE_MAIN[1] if rng.random() < 0.6 else TR0 - sl
        a = float(rng.uniform(0.07, 0.16))
        ramp = np.linspace(1.0, 0.0, sl, dtype=np.float32)[:, None] ** 1.5
        hann = np.hanning(sw + 2)[1:-1].astype(np.float32)[None, :]
        ys = np.clip(np.arange(y_start, y_start + sl), 0, H - 1)
        arr[ys[:, None], np.arange(sx - sw // 2, sx - sw // 2 + sw)[None, :]] *= (1.0 - a * ramp * hann)[..., None]
    # 颗粒
    arr += rng.normal(0, 1.6, (H, W, 3)).astype(np.float32)
    return np.clip(arr, 0, 255)


# ─────────────────────────── 窗框（铝框） ───────────────────────────

def frame_mask():
    """窗框像素掩码：外框四边 + 中横档"""
    m = np.zeros((H, W), bool)
    m[:FT, :] = True
    m[H - FB:, :] = True
    m[:, :FL] = True
    m[:, W - FR:] = True
    m[TR0:TR1, FL:W - FR] = True
    return m


def paint_frame(arr, rng, base=(86, 88, 92), hi=None, dark_top=False, warm_rim=None):
    """在 arr 上绘制阳极氧化深灰铝框（细竖向拉丝 + 倒角亮/暗边 + 四角拼缝）。
    hi: None 走常规；warm_rim: 给亮窗用暖色内沿反光。"""
    mask = frame_mask()
    base = col(*base)
    # 拉丝：沿 x 的细噪（每列一个值）
    brush = smooth_noise_1d(W, rng, 1.2) * 4.0
    frame = np.ones((H, W, 3), np.float32) * base
    frame += brush[None, :, None]
    # 框内上下明暗：上框稍亮、窗台稍暗
    yy, xx = yy_xx()
    frame += (np.clip(1.0 - yy / 120.0, 0, 1) * 7.0)[..., None]
    frame -= (np.clip((yy - (H - 90)) / 90.0, 0, 1) * 10.0)[..., None]
    # 细颗粒
    frame += rng.normal(0, 1.4, (H, W, 3)).astype(np.float32)
    arr[mask] = frame[mask]

    # —— 倒角亮/暗边（只画在框面上）——
    def row_add(y, x0, x1, v):
        ys = np.clip(y, 0, H - 1)
        arr[ys, x0:x1] += v

    def col_add(x, y0, y1, v):
        xs = np.clip(x, 0, W - 1)
        arr[y0:y1, xs] += v

    lite = col(30, 30, 32) if hi is None else col(*hi)
    # 外轮廓：2px 深线，保证与混凝土交界处利落
    arr[:2, :] -= 30
    arr[-2:, :] -= 26
    arr[:, :2] -= 26
    arr[:, -2:] -= 26
    # 上框下沿亮边（朝下？不——朝上的倒角才受光：上框内侧下沿是凹角，压暗）
    row_add(FT - 3, 0, W, -26)        # 上框内侧下沿阴影
    row_add(FT - 5, 0, W, lite * 0.55)  # 其上一线亮
    # 横档：上沿亮、下沿暗
    row_add(TR0, FL, W - FR, lite * 0.8)
    row_add(TR0 + 1, FL, W - FR, lite * 0.4)
    row_add(TR1 - 2, FL, W - FR, -30)
    row_add(TR1 - 1, FL, W - FR, -20)
    # 窗台：顶面强亮（受天光/阳光），底面压暗，下沿深线
    row_add(H - FB, FL, W - FR, lite * 1.25)
    row_add(H - FB + 1, FL, W - FR, lite * 0.75)
    row_add(H - FB + 2, FL, W - FR, lite * 0.35)
    row_add(H - 5, 0, W, -34)
    row_add(H - 4, 0, W, -18)
    # 左右竖框：内侧亮/暗倒角
    col_add(FL - 2, FT, H - FB, lite * 0.55)
    col_add(FL - 1, FT, H - FB, lite * 0.30)
    col_add(FL, FT, H - FB, -22)
    col_add(W - FR - 1, FT, H - FB, -20)
    col_add(W - FR, FT, H - FB, -28)
    # 四角 45° 拼缝（1px 暗线）
    for (cx, cy, dx, dy) in ((FL, FT, 1, 1), (W - FR - 1, FT, -1, 1),
                             (FL, H - FB - 1, 1, -1), (W - FR - 1, H - FB - 1, -1, -1)):
        for k in range(16):
            arr[cy + dy * k, cx + dx * k] -= 22
    # 横档与竖框交接的拼缝
    for x in (FL, W - FR - 1):
        arr[TR0:TR1, x] -= 20

    # 玻璃内侧阴影：框在玻璃上投下的暗边（上沿/左沿重，右沿/下沿轻）
    for (x0, y0, x1, y1) in (PANE_TOP, PANE_MAIN):
        sh = np.zeros((y1 - y0, x1 - x0), np.float32)
        hh, ww = sh.shape
        sh[:10, :] = np.linspace(0.42, 0.0, 10)[:, None]
        sh[:, :5] = np.maximum(sh[:, :5], np.linspace(0.22, 0.0, 5)[None, :].repeat(hh, 0))
        sh[:, -4:] = np.maximum(sh[:, -4:], np.linspace(0.0, 0.14, 4)[None, :])
        sh[-5:, :] = np.maximum(sh[-5:, :], np.linspace(0.0, 0.16, 5)[:, None])
        arr[y0:y1, x0:x1] *= (1.0 - sh)[..., None]
    # 亮窗的框内沿暖色/冷色反光（光从玻璃里打出来，勾一圈亮边）
    if warm_rim is not None:
        rc = col(*warm_rim)
        for (x0, y0, x1, y1) in (PANE_TOP, PANE_MAIN):
            arr[y1 - 1, x0:x1] = np.clip(arr[y1 - 1, x0:x1] + rc * 0.55, 0, 255)
            arr[y1, x0:x1] = np.clip(arr[y1, x0:x1] + rc * 0.25, 0, 255)
            arr[y0:y1, x0] = np.clip(arr[y0:y1, x0] + rc * 0.22, 0, 255)
            arr[y0:y1, x1 - 1] = np.clip(arr[y0:y1, x1 - 1] + rc * 0.22, 0, 255)
    return arr


# ─────────────────────────── 5 个变体 ───────────────────────────

def make_dark(rng):
    arr = glass_dark_base(rng)
    arr = paint_frame(arr, rng, base=(84, 86, 90), hi=(30, 30, 32))
    return np.clip(arr, 0, 255)


def make_blind(rng):
    """半拉百叶：主窗上半段（304..~700）覆盖米灰铝百叶，叶片受光自亮到暗"""
    arr = glass_dark_base(rng)
    x0, y0, x1, y1 = PANE_MAIN
    y_slat0 = y0 + 4
    y_slat1 = y0 + 398            # 百叶下沿 ≈ 主窗 57%
    step, slat_h = 12, 8
    r = np.random.default_rng(912)
    yy, xx = np.mgrid[y_slat0:y_slat1, x0:x1].astype(np.float32)
    out = arr[y_slat0:y_slat1, x0:x1].copy()
    row = ((yy - y_slat0) % step)
    in_slat = row < slat_h
    # 每片叶片的亮度差
    idx = ((yy - y_slat0) // step).astype(np.int32)
    rowj = r.normal(0, 0.045, (idx.max() + 1, 1)).astype(np.float32)
    # 叶片宽向微弯（模拟拉绳受力）：按 x 的位移扰动
    wave = (np.sin((xx - x0) / 74.0 + idx * 0.55) * 1.4).astype(np.float32)
    t_all = (yy - y_slat0) / (y_slat1 - y_slat0)
    # 叶片基础色：米灰（受天光），向下渐暗（下方受上部叶片阴影）
    c_hi = col(170, 163, 149)
    c_lo = col(103, 98, 88)
    base = c_hi[None, None, :] * (1 - t_all[..., None]) + c_lo[None, None, :] * t_all[..., None]
    base = base * (1.0 + rowj[idx])
    # 叶片上缘亮、下缘暗
    rim_hi = (row < 2)
    rim_lo = (row >= slat_h - 2) & in_slat
    base = base + np.where(rim_hi & in_slat, 16.0, 0.0)[..., None]
    base = base - np.where(rim_lo, 22.0, 0.0)[..., None]
    # 叶间缝：深色缝 + 一丝暖反光
    gap = ~in_slat
    gap_col = np.where((row >= slat_h).astype(bool)[..., None],
                       col(30, 29, 27)[None, None, :] * np.ones_like(base), col(24, 23, 22)[None, None, :] * np.ones_like(base))
    slat_img = np.where(in_slat[..., None], base, gap_col)
    # 叶片区左/右边缘的框阴影（竖框投影）
    dx = np.minimum(xx - x0, (x1 - 1) - xx)
    edge_sh = np.clip(1.0 - dx / 26.0, 0, 1) ** 1.6 * 0.35
    slat_img *= (1 - edge_sh)[..., None]
    out = np.where(in_slat[..., None] | gap[..., None], slat_img, out)
    arr[y_slat0:y_slat1, x0:x1] = out
    # 底轨：一根较厚的叶片收尾
    arr[y_slat1:y_slat1 + 8, x0:x1] = col(128, 122, 110)
    arr[y_slat1:y_slat1 + 2, x0:x1] += 16
    arr[y_slat1 + 6:y_slat1 + 8, x0:x1] -= 28
    # 两条拉绳
    for cx in (x0 + 118, x0 + 338):
        arr[y0:y_slat1, cx:cx + 2] = arr[y0:y_slat1, cx:cx + 2] * 0.55 + col(120, 114, 102) * 0.45
    # 百叶下沿在玻璃上投影
    sh = np.linspace(0.30, 0.0, 26)[:, None, None]
    arr[y_slat1 + 8:y_slat1 + 34, x0:x1] *= (1 - sh)
    arr = paint_frame(arr, rng, base=(84, 86, 90), hi=(30, 30, 32))
    return np.clip(arr, 0, 255)


def make_lit_warm(rng):
    """暖光窗：室内暖黄灯光透出（吊顶灯带 + 隔断/显示器/椅背剪影），峰值不过 248"""
    yy, xx = yy_xx()
    arr = np.zeros((H, W, 3), np.float32)
    # 主窗发光底：中心亮、四周暗
    d = np.sqrt(((xx - 256) / 300.0) ** 2 + ((yy - 600) / 470.0) ** 2)
    v = np.clip(1.0 - d, 0, 1)
    core = col(250, 218, 152)
    edge = col(160, 102, 54)
    glow = edge[None, None, :] * (1 - v[..., None]) + core[None, None, :] * v[..., None]
    # 上亮子略暗的暖光
    arr[:] = glow
    # 吊顶灯带（主窗上部一条柔光）
    lamp = np.zeros((H, W), np.float32)
    lamp[338:362, 104:412] = 1.0
    lamp[398:410, 170:346] = 0.55
    lamp = blur2d(lamp, 14)
    arr += lamp[..., None] * col(255, 240, 198) * 0.70
    # 靠窗渐变：顶部/底部稍压暗
    g = vgrad(0, H, [(0.0, (255, 255, 255)), (0.12, (255, 255, 255)), (1.0, (186, 162, 128))])
    arr *= (g / 255.0)[:, None, :]
    # 上亮子单独提亮一档（靠近吊顶，受光更足）
    arr[FT:TR0, FL:W - FR] *= 1.10
    # 室内剪影：隔断带、显示器、椅背、绿植
    def rect_a(x0, y0, x1, y1, c, a, soft=3):
        m = np.zeros((H, W), np.float32)
        m[y0:y1, x0:x1] = 1.0
        m = blur2d(m, soft)
        arr[:] = arr * (1 - a * m[..., None]) + col(*c) * (a * m[..., None])
    rect_a(20, 806, 492, 862, (94, 50, 20), 0.55)          # 工位隔断
    rect_a(298, 726, 372, 800, (60, 30, 12), 0.52, 2)       # 显示器
    rect_a(308, 808, 362, 814, (60, 30, 12), 0.45, 1)       # 显示器底座
    rect_a(96, 760, 168, 812, (98, 52, 22), 0.36, 4)        # 椅背
    rect_a(60, 660, 92, 812, (74, 40, 18), 0.30, 4)         # 文件柜
    # 盆栽剪影（椭圆叶团）
    for (cx, cy, rx, ry) in ((424, 742, 34, 46), (444, 706, 22, 24)):
        m = np.exp(-(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2) * 1.4)
        arr[:] = arr * (1 - 0.42 * m[..., None]) + col(46, 40, 18) * (0.42 * m[..., None])
    # 微粒噪
    arr += rng.normal(0, 1.5, (H, W, 3)).astype(np.float32)
    arr = paint_frame(arr, rng, base=(42, 35, 26), hi=(58, 46, 30), warm_rim=(210, 150, 70))
    return np.clip(arr, 0, 248)


def make_lit_cool(rng):
    """冷白荧光灯窗：双灯管 + 成排工位剪影，色调偏青白"""
    yy, xx = yy_xx()
    arr = np.zeros((H, W, 3), np.float32)
    d = np.sqrt(((xx - 256) / 310.0) ** 2 + ((yy - 590) / 480.0) ** 2)
    v = np.clip(1.0 - d, 0, 1)
    core = col(226, 238, 248)
    edge = col(96, 118, 136)
    arr[:] = edge[None, None, :] * (1 - v[..., None]) + core[None, None, :] * v[..., None]
    # 荧光灯管：两条亮线 + 柔光
    lamp = np.zeros((H, W), np.float32)
    lamp[344:356, 110:404] = 1.0
    lamp[402:411, 152:362] = 0.6
    lamp = blur2d(lamp, 10)
    arr += lamp[..., None] * col(252, 253, 255) * 0.66
    g = vgrad(0, H, [(0.0, (255, 255, 255)), (0.1, (255, 255, 255)), (1.0, (150, 164, 176))])
    arr *= (g / 255.0)[:, None, :]
    def rect_a(x0, y0, x1, y1, c, a, soft=3):
        m = np.zeros((H, W), np.float32)
        m[y0:y1, x0:x1] = 1.0
        m = blur2d(m, soft)
        arr[:] = arr * (1 - a * m[..., None]) + col(*c) * (a * m[..., None])
    # 成排显示器 + 工位隔断
    for (mx0, mx1) in ((70, 136), (150, 216), (230, 296), (310, 376), (390, 456)):
        rect_a(mx0, 706, mx1, 780, (46, 60, 74), 0.58, 2)
        rect_a(mx0 + 10, 786, mx1 - 10, 794, (46, 60, 74), 0.45, 1)
    rect_a(20, 832, 492, 884, (52, 68, 84), 0.52)
    rect_a(20, 884, 492, 930, (62, 78, 94), 0.30)
    arr += rng.normal(0, 1.4, (H, W, 3)).astype(np.float32)
    arr = paint_frame(arr, rng, base=(30, 32, 36), hi=(46, 50, 56), warm_rim=(168, 190, 212))
    return np.clip(arr, 0, 248)


def make_broken(rng):
    """破窗（R567-b11 重绘）：室内暗部有层次 + 残片收敛到边角 + 断口不再刺白。

    旧版问题（b8/b9/b10 放大实拍）：主窗 80% 是纯黑洞口，左上/右下两块大残片 + 底边一排
    白牙，断口线 2px 纯白 → 远看像卡通撕纸黑块，是全塔最扎眼的一类窗。
    新版：① 洞内不再纯黑——顶部深蓝灰 (30,34,42) 渐到 (10,12,16)，加极暗后墙横带/竖柱剪影
    与地面微反光；② 残片缩小并贴边角（左上 150×170、右下 120×200、底边矮齿 10–40px），
    颜色压到灰蓝 (70,84,100)→(26,34,44)；③ 断口亮线改 1px、亮度 0.55 且带透明度，
    裂纹亮度同样减半；④ 加少量浮尘噪点。结构/尺寸/窗框绘制与原版完全一致。
    """
    yy, xx = yy_xx()
    arr = np.zeros((H, W, 3), np.float32)
    # ① 室内暗部：上亮下暗的深蓝灰渐变（不再纯黑）
    g = vgrad(0, H, [(0.0, (32, 36, 44)), (0.45, (19, 22, 28)), (1.0, (10, 12, 16))])
    arr[:] = g[:, None, :]
    # 洞内深处隐约的室内结构：后墙横带 + 一根竖柱剪影 + 地面微反光（全部低对比）
    for (yb, amp, sg) in ((470, 1.0, 22.0), (760, 0.55, 30.0)):
        band = np.exp(-((yy - yb) / sg) ** 2)
        arr += band[..., None] * np.array([13, 15, 19], np.float32) * amp
    colm = np.exp(-((xx - 150) / 14.0) ** 2) * np.clip((yy - 330) / 40.0, 0, 1) * np.clip((900 - yy) / 60.0, 0, 1)
    arr -= colm[..., None] * np.array([9, 10, 12], np.float32)
    floor = np.clip((yy - 830) / 170.0, 0, 1) * 0.5
    arr += floor[..., None] * np.array([16, 18, 22], np.float32)

    shard_m = np.zeros((H, W), np.float32)   # 【b11】残片掩膜：裂纹只允许画在残片/亮子玻璃内，禁止悬在黑洞里

    def shard(poly_pts, sky=(72, 86, 102), dark=(26, 34, 44)):
        """多边形玻璃残片：填充灰蓝反射渐变 + 斜向柔光 + 1px 低亮断口线"""
        nonlocal shard_m
        im = Image.new("L", (W, H), 0)
        ImageDraw.Draw(im).polygon(poly_pts, fill=255)
        m = np.asarray(im, np.float32) / 255.0
        shard_m = np.maximum(shard_m, m)
        ys = [p[1] for p in poly_pts]
        y0, y1 = min(ys), max(ys)
        t = np.clip((yy - y0) / max(1.0, (y1 - y0)), 0, 1)
        c = col(*sky)[None, None, :] * (1 - t[..., None]) + col(*dark)[None, None, :] * t[..., None]
        band = np.exp(-(((xx * 0.6 + yy * 0.8) - 560) / 70.0) ** 2) * 0.35
        c = c + band[..., None] * col(44, 54, 66)
        arr[:] = arr * (1 - m[..., None]) + c * m[..., None]
        # 断口亮线：1px、亮度 0.55（旧版 2px×0.95 纯白刺眼）
        im2 = Image.new("L", (W, H), 0)
        ImageDraw.Draw(im2).line(poly_pts + [poly_pts[0]], fill=255, width=1)
        e = np.asarray(im2, np.float32) / 255.0
        arr[:] = np.clip(arr + e[..., None] * col(150, 168, 184) * 0.55, 0, 250)

    def crack(x0, y0, ang, steps, gain=0.5):
        x, y, a = float(x0), float(y0), float(ang)
        for _ in range(steps):
            a += (rng.random() - 0.5) * 0.55
            x += np.cos(a) * 1.3
            y += np.sin(a) * 1.3
            xi, yi = int(x), int(y)
            in_top = (PANE_TOP[1] <= yi < PANE_TOP[3] and PANE_TOP[0] <= xi < PANE_TOP[2])
            if 0 <= xi < W and 0 <= yi < H and (shard_m[yi, xi] > 0.5 or in_top):
                arr[yi, xi] = np.clip(arr[yi, xi] * 0.55 + col(128, 146, 162) * gain, 0, 220)
                if rng.random() < 0.15 and 0 <= xi + 1 < W and (shard_m[yi, xi + 1] > 0.5 or in_top):
                    arr[yi, xi + 1] = np.clip(arr[yi, xi + 1] * 0.6 + col(108, 124, 138) * gain * 0.8, 0, 220)

    x0, y0, x1, y1 = PANE_MAIN
    # 左上角残片：收敛为 150 宽 × 170 高内的小锯齿（旧版 250×300 太大）
    pts_tl = [(x0, y0), (x0 + 150, y0)]
    px, py = x0 + 150, y0
    for k in range(1, 7):
        px -= int(rng.integers(14, 32)); py += int(rng.integers(12, 30))
        pts_tl.append((max(x0 + 22, px), min(y0 + 170, py)))
    pts_tl += [(x0 + 58, y0 + 150), (x0 + 30, y0 + 162), (x0, y0 + 166)]
    shard(pts_tl)
    # 右下角残片：约 120 宽 × 210 高（旧版 190×340）
    pts_br = [(x1, y1), (x1 - 122, y1)]
    px, py = x1 - 122, y1
    for k in range(1, 6):
        px += int(rng.integers(12, 28)); py -= int(rng.integers(18, 40))
        pts_br.append((min(x1 - 22, px), max(y1 - 210, py)))
    pts_br += [(x1 - 58, y1 - 188), (x1 - 24, y1 - 170), (x1, y1 - 196)]
    shard(pts_br)
    # 底边矮齿：高度 10–40px、颜色更沉（旧版 26–88px 一排亮白牙）
    base_pts = [(x0, y1)]
    xs = x0
    while xs < x1 - 46:
        xs += int(rng.integers(30, 62))
        hgt = int(rng.integers(10, 40))
        base_pts.append((min(xs, x1), y1 - hgt))
        base_pts.append((min(xs + 14, x1), y1))
    base_pts.append((x1, y1))
    shard(base_pts, sky=(46, 58, 72), dark=(18, 24, 32))
    # 左下角小楔形残片 + 顶边右端小残片（补一点不对称残存感）
    shard([(x0, y1), (x0, y1 - 78), (x0 + 40, y1 - 36), (x0 + 74, y1)])
    shard([(x1, y0), (x1 - 56, y0), (x1 - 20, y0 + 34), (x1, y0 + 52)], sky=(66, 80, 96), dark=(24, 30, 40))
    # 裂纹：只画在尚存的玻璃残片内部（不悬空在黑色洞口里）
    for (sx, sy, ang, st, g_) in ((x0 + 92, y0 + 120, -2.3, 62, 0.46), (x0 + 104, y0 + 96, -1.1, 46, 0.42),
                                  (x1 - 74, y1 - 150, 0.9, 58, 0.46), (x1 - 92, y1 - 122, 2.4, 40, 0.42),
                                  (x0 + 52, y0 + 152, 2.9, 36, 0.40)):
        crack(sx, sy, ang, st, g_)
    # 上亮子：尚存玻璃，但一道贯穿斜裂纹（裂纹亮度减半）
    ut = (PANE_TOP[0], PANE_TOP[1], PANE_TOP[2], PANE_TOP[3])
    sky = vgrad(0, H, [(0.0, (92, 108, 122)), (0.30, (60, 72, 84))])[ut[1]:ut[3]]
    arr[ut[1]:ut[3], ut[0]:ut[2]] = sky[:, None, :]
    crack(ut[0] + 40, ut[1] + 120, -0.35, 190, 0.48)
    crack(ut[0] + 40, ut[1] + 120, 0.42, 110, 0.44)
    # 浮尘噪点（洞内也保留轻微空气感）
    arr += rng.normal(0, 1.6, (H, W, 3)).astype(np.float32)
    arr = paint_frame(arr, rng, base=(84, 86, 90), hi=(30, 30, 32))
    return np.clip(arr, 0, 255)


def oneline(pts):
    return pts


# ─────────────────────────── 入库（VTF + VMT） ───────────────────────────

def write_vtf(path, img):
    """srctools 写 VTF 7.4，未压缩 BGR888 + mip 链（同 R565 HQ 口径，无 DXT 块痕）"""
    from srctools.vtf import VTF, VTFFlags, ImageFormats
    w, h = img.size
    vtf = VTF(w, h, version=(7, 4), flags=VTFFlags(0), fmt=ImageFormats.BGR888, bump_scale=1.0)
    frame = vtf.get()
    bgr = np.asarray(img.convert("RGB"), np.uint8)[:, :, ::-1].copy()
    frame.copy_from(bgr.tobytes(), ImageFormats.BGR888)
    vtf.compute_mipmaps()
    with open(path, "wb") as f:
        vtf.save(f)


VMT = {
    # 暗玻：菲涅尔 phong（冷色）+ 弱环境反射
    "tower_win_dark": '''"LightmappedGeneric"
{
\t"$basetexture" "coord2map/tower_win_dark"
\t"$surfaceprop" "glass"
\t"$phong" "1"
\t"$phongexponent" "150"
\t"$phongboost" "0.34"
\t"$phongtint" "[0.52 0.64 0.78]"
\t"$phongfresnelranges" "[0.05 0.2 0.5]"
\t"%keywords" "l4d2,city,window"
}
''',
    "tower_win_blind": '''"LightmappedGeneric"
{
\t"$basetexture" "coord2map/tower_win_blind"
\t"$surfaceprop" "glass"
\t"$phong" "1"
\t"$phongexponent" "90"
\t"$phongboost" "0.18"
\t"$phongtint" "[0.55 0.60 0.68]"
\t"$phongfresnelranges" "[0.05 0.2 0.5]"
\t"%keywords" "l4d2,city,window"
}
''',
    "tower_win_broken": '''"LightmappedGeneric"
{
\t"$basetexture" "coord2map/tower_win_broken"
\t"$surfaceprop" "glass"
\t"$phong" "1"
\t"$phongexponent" "120"
\t"$phongboost" "0.22"
\t"$phongtint" "[0.50 0.60 0.72]"
\t"$phongfresnelranges" "[0.05 0.2 0.5]"
\t"%keywords" "l4d2,city,window"
}
''',
    # 亮窗：UnlitGeneric 自发光（与 window_lit_warm/cool 同口径）
    "tower_win_lit": '''"UnlitGeneric"
{
\t"$basetexture" "coord2map/tower_win_lit"
\t"$surfaceprop" "glass"
\t"%keywords" "l4d2,city,window"
}
''',
    "tower_win_lit_cool": '''"UnlitGeneric"
{
\t"$basetexture" "coord2map/tower_win_lit_cool"
\t"$surfaceprop" "glass"
\t"%keywords" "l4d2,city,window"
}
''',
}


def main():
    os.makedirs(out_dir, exist_ok=True)
    pos = [a for a in sys.argv[1:] if not a.startswith("--")]
    only = pos[0] if pos else ""
    deploy = "--no-deploy" not in sys.argv
    jobs = {
        "tower_win_dark": (make_dark, 3001),
        "tower_win_blind": (make_blind, 3002),
        "tower_win_lit": (make_lit_warm, 3003),
        "tower_win_lit_cool": (make_lit_cool, 3004),
        "tower_win_broken": (make_broken, 3005),
    }
    thumbs = []
    for name, (fn, seed) in jobs.items():
        if only and only != name:
            continue
        rng = np.random.default_rng(seed)
        arr = fn(rng)
        img = Image.fromarray(arr.astype(np.uint8), "RGB")
        png = os.path.join(out_dir, name + ".png")
        img.save(png)
        g = np.asarray(img.convert("L"), np.float32).reshape(-1)
        p5, p50, p95 = np.percentile(g, [5, 50, 95])
        print(f"{name:20s} mean={g.mean():6.1f} p5={p5:5.1f} p50={p50:5.1f} p95={p95:5.1f} span={p95 - p5:5.1f} max={g.max():.0f}", flush=True)
        thumbs.append(img.resize((192, 384), Image.LANCZOS))
        # VTF + VMT 入库并镜像
        write_vtf(os.path.join(out_dir, name + ".vtf"), img)
        with open(os.path.join(out_dir, name + ".vmt"), "w", encoding="ascii") as f:
            f.write(VMT[name])
        if deploy:
            os.makedirs(REPO_MAT, exist_ok=True)
            os.makedirs(GAME_MAT, exist_ok=True)
            for ext in ("vtf", "vmt"):
                for dst in (REPO_MAT, GAME_MAT):
                    with open(os.path.join(out_dir, f"{name}.{ext}"), "rb") as fi, open(os.path.join(dst, f"{name}.{ext}"), "wb") as fo:
                        fo.write(fi.read())
            md5 = hashlib.md5(open(os.path.join(out_dir, name + ".vtf"), "rb").read()).hexdigest().upper()
            print(f"   deployed  {name}.vtf md5={md5}", flush=True)

    if thumbs:
        sheet = Image.new("RGB", (192 * len(thumbs) + 8 * (len(thumbs) - 1), 384), (30, 30, 30))
        for i, t in enumerate(thumbs):
            sheet.paste(t, (i * 200, 0))
        sheet.save(os.path.join(out_dir, "_sheet.jpg"), quality=92)
        print("sheet ->", os.path.join(out_dir, "_sheet.jpg"))


if __name__ == "__main__":
    main()