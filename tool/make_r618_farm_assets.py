# -*- coding: utf-8 -*-
"""
R618 田类资产生成器（金色小麦 / 水稻 / 玉米 / 油菜 / 甘蔗 / 水田与农田地面材质）
================================================================================
用途：
  1. 从已确认可用的 `tool/farm_assets_src/wheat_atlas_base.png` 重新调色生成
     “金色麦穗”图集（不再沿用旧 VMT 的深褐色 `$color2`，也不覆盖官方同名材质）；
  2. 程序化绘制 4 套透明背景作物图集（水稻、玉米、油菜、甘蔗）与 4 套可无缝平铺
     的地面/水面材质（耕土、水田泥、草埂、田水），全部带法线贴图；
  3. 用纯 Python 写 SMD/QC 并调用 studiomdl 编译 5 套静态作物模型
     （`models/props_foliage/coord2map_*_s01.mdl`）；
  4. 把 VMT/VTF 部署到仓库与游戏 loose，把模型四件套部署到
     `tool/generated/farm/models/props_foliage` 与游戏 loose，供 coord2map 打包进
     每张田类地图的 `<map>.assets`，不依赖目标机器预装任何旧自定义材质。

注意：
  - `.vtf` 与模型二进制按仓库白名单规则不入 git，本脚本是它们的唯一可复现来源；
  - 需要 Python 包：numpy、Pillow、srctools；studiomdl 使用游戏 bin 目录内的版本；
  - 所有路径、尺寸与随机种子固定，重复运行应得到相同产物（可用 --force 重建）。
"""
from __future__ import annotations

import argparse
import hashlib
import math
import random
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from srctools.vtf import VTF, VTFFlags, ImageFormats

# ---------------------------------------------------------------------------
# 路径与常量
# ---------------------------------------------------------------------------
REPO = Path(__file__).resolve().parent.parent
SRC_WHEAT_ATLAS = REPO / "tool" / "farm_assets_src" / "wheat_atlas_base.png"
STAGE_DEFAULT = Path(r"D:\L4D2_Work\_r618_farm_assets")
GAME_DEFAULT = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")

REPO_MAT_GENERIC = REPO / "materials" / "coord2map"
REPO_MAT_CROPS = REPO / "materials" / "models" / "props_foliage"
# 【R637】仓库作物模型真源（R636 起随源码分发）；脚本优先从这里取模型，缺失才调 studiomdl。
REPO_MODELS = REPO / "models" / "props_foliage"
GEN_MAT_GENERIC = REPO / "tool" / "generated" / "materials" / "coord2map"
GEN_MAT_CROPS = REPO / "tool" / "generated" / "materials" / "models" / "props_foliage"
GEN_MODELS = REPO / "tool" / "generated" / "farm" / "models" / "props_foliage"
GEN_PREVIEW = REPO / "tool" / "generated" / "farm" / "preview"

# 5 种作物：模型名、材质名、图集尺寸/网格、模型排布参数、摇摆参数
# 【R619-M3】实拍全分辨率目检发现旧参数（6×6 格×4 交叉面、麦高 138u）过密过高，
# 4 层交叉面把透明底完全叠死，画面读成“金色木板墙”，不像麦穗。改为 3×3 格×2 交叉面，
# 卡片宽/株高按真实作物比例收敛：既保留 190×150u 种植间距下的满铺感，又让单株轮廓可见。
CROPS = {
    "wheat": {
        "label": "金色小麦",
        "model": "coord2map_wheat_s01",
        "mat": "coord2map_wheatfield",
        # 【R619-M3】源图集 wheat_atlas_base.png 实际是 2×2 个 512 格，旧代码按 4×4 切格
        # 把每丛麦子从中间劈成两块直角边，导致实拍呈金色木板墙；改按真实 2×2 图集取样。
        "atlas_grid": 2,
        # 【R619-M3 三调】4×4 已摆脱木板墙，但成排株丛间仍露出条状裸土；加密到 5×5、
# 步距 56u（单格仍保留真实麦穗透明轮廓），让成熟麦田冠层连成金色麦浪。
        "grid": 5, "step": 56.0, "planes": 2,
        "card_w": 50.0, "height": 88.0, "sway_h": 96, "sway_r": 24, "sway_s": 0.24,
    },
    "rice": {
        "label": "水稻",
        "model": "coord2map_rice_s01",
        "mat": "coord2map_ricefield",
        # 【R619-M3 二调】4×4 水田稻丛间露水面过多、像插秧空行；增到 5×5 步距 60u，
        # 保持丛间水光可见同时让稻株冠层达到成田密度。
        "grid": 5, "step": 60.0, "planes": 2,
        "card_w": 48.0, "height": 68.0, "sway_h": 72, "sway_r": 22, "sway_s": 0.20,
    },
    "corn": {
        "label": "玉米",
        "model": "coord2map_corn_s01",
        "mat": "coord2map_cornfield",
        "grid": 3, "step": 96.0, "planes": 2,
        "card_w": 78.0, "height": 120.0, "sway_h": 120, "sway_r": 32, "sway_s": 0.16,
    },
    "rapeseed": {
        "label": "油菜",
        "model": "coord2map_rapeseed_s01",
        "mat": "coord2map_rapeseedfield",
        "grid": 3, "step": 92.0, "planes": 2,
        "card_w": 58.0, "height": 78.0, "sway_h": 82, "sway_r": 26, "sway_s": 0.22,
    },
    "sugarcane": {
        "label": "甘蔗",
        "model": "coord2map_sugarcane_s01",
        "mat": "coord2map_sugarcanefield",
        "grid": 3, "step": 94.0, "planes": 2,
        "card_w": 84.0, "height": 134.0, "sway_h": 138, "sway_r": 34, "sway_s": 0.18,
    },
}
MODEL_EXTS = ("mdl", "vvd", "dx90.vtx")  # 静态作物无碰撞，studiomdl 不产 .phy

# ---------------------------------------------------------------------------
# VTF 写入（均带完整 mip 链）
# ---------------------------------------------------------------------------
def write_vtf_rgba(path: Path, img: Image.Image) -> None:
    """写带 8bit alpha 的 RGBA8888 VTF；显式置 EIGHTBITALPHA 否则引擎把透明底当全黑。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    img = img.convert("RGBA")
    w, h = img.size
    vtf = VTF(w, h, version=(7, 4), fmt=ImageFormats.RGBA8888, bump_scale=1.0)
    vtf.flags |= VTFFlags.EIGHTBITALPHA
    frame = vtf.get()
    frame.copy_from(img.tobytes(), ImageFormats.RGBA8888)
    vtf.compute_mipmaps()
    with open(path, "wb") as f:
        vtf.save(f)


def write_vtf_bgr(path: Path, img: Image.Image, normal: bool = False) -> None:
    """写未压缩 BGR888 VTF；法线图加 NORMAL 标记，与 R565/R605 管线口径一致。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    img = img.convert("RGB")
    w, h = img.size
    flags = VTFFlags.NORMAL if normal else VTFFlags(0)
    vtf = VTF(w, h, version=(7, 4), flags=flags, fmt=ImageFormats.BGR888, bump_scale=1.0)
    frame = vtf.get()
    arr = np.asarray(img, np.uint8)[:, :, ::-1].copy()  # RGB -> BGR
    frame.copy_from(arr.tobytes(), ImageFormats.BGR888)
    vtf.compute_mipmaps()
    with open(path, "wb") as f:
        vtf.save(f)


def md5_file(path: Path) -> str:
    """返回文件 MD5，用于清单记录与报告引用。"""
    h = hashlib.md5()
    with open(path, "rb") as f:
        for _chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(_chunk)
    return h.hexdigest().upper()


# ---------------------------------------------------------------------------
# 小麦图集：把旧“枯黄/深褐”小麦重新调成饱满金色（保留原图真实麦穗细节）
# ---------------------------------------------------------------------------
def make_wheat_atlas() -> tuple[Image.Image, dict]:
    """读取仓库内小麦源图集，按亮度重映射到三段金色色带，并保留 18% 原图色相。"""
    if not SRC_WHEAT_ATLAS.exists():
        raise FileNotFoundError(f"缺少小麦源图集：{SRC_WHEAT_ATLAS}")
    base = Image.open(SRC_WHEAT_ATLAS).convert("RGBA")
    arr = np.asarray(base, np.float32)
    rgb = arr[..., :3]
    alpha = arr[..., 3]
    lum = (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]) / 255.0
    # 仅对有效像素做调色；旧图像素亮度集中在 0.25~0.62，拉宽到 0~1 才能出“亮金”
    t = np.clip((lum - 0.14) / 0.50, 0.0, 1.0)
    shadow = np.array([102.0, 68.0, 20.0], np.float32)   # 茎秆暗部：暖赭色，不压成黑褐
    mid = np.array([214.0, 164.0, 48.0], np.float32)     # 主体金黄
    high = np.array([252.0, 228.0, 132.0], np.float32)   # 麦芒高光
    low_w = np.clip(t * 2.0, 0.0, 1.0)[..., None]
    high_w = np.clip(t * 2.0 - 1.0, 0.0, 1.0)[..., None]
    pal = shadow * (1.0 - low_w) + mid * low_w + (high - mid) * high_w
    # 保留少量原始纹理明暗/色相变化，避免纯色塑料感
    out = pal * 0.82 + rgb * 0.18
    out[..., 0] = np.clip(out[..., 0] * 1.04 + 4.0, 0.0, 255.0)
    out[..., 1] = np.clip(out[..., 1] * 1.01, 0.0, 255.0)
    out[..., 2] = np.clip(out[..., 2] * 0.90, 0.0, 255.0)
    rgba = np.dstack([out, alpha]).astype(np.uint8)
    img = Image.fromarray(rgba, "RGBA")
    opaque = rgba[rgba[..., 3] > 128]
    avg = tuple(round(float(x), 1) for x in opaque[:, :3].mean(axis=0))
    # 目标：亮金麦穗平均色 R>=185, G>=145, B<=95；低饱和灰褐判为不达标
    stats = {
        "opaque_pixels": int(len(opaque)),
        "avg_rgb": list(avg),
        "golden_ok": bool(avg[0] >= 185 and avg[1] >= 145 and avg[2] <= 100),
    }
    return img, stats


# ---------------------------------------------------------------------------
# 程序化作物图集：4×4 变体，透明背景，2× 超采样抗锯齿
# ---------------------------------------------------------------------------
def _lerp_col(c0, c1, t):
    """颜色线性插值，返回整数 RGB 元组。"""
    return tuple(int(round(c0[i] + (c1[i] - c0[i]) * t)) for i in range(3))


def _bezier(p0, p1, p2, n=14):
    """二次贝塞尔离散点列。"""
    out = []
    for i in range(n):
        t = i / (n - 1)
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        out.append((x, y))
    return out


def _draw_stroke(draw, p0, p1, p2, w0, w1, c0, c1, n=14):
    """沿贝塞尔曲线画一条由粗到细、由暗到亮的茎/叶脉。"""
    pts = _bezier(p0, p1, p2, n)
    for i in range(len(pts) - 1):
        t = i / max(1, len(pts) - 2)
        w = max(1, int(round(w0 + (w1 - w0) * t)))
        col = _lerp_col(c0, c1, t) + (255,)
        draw.line([pts[i], pts[i + 1]], fill=col, width=w)


def _draw_leaf(draw, p0, p1, p2, w0, c0, c1, midrib=True):
    """沿曲线画一片两端收尖的阔叶（玉米/甘蔗/油菜叶），可带浅色中脉。"""
    pts = _bezier(p0, p1, p2, 18)
    left, right = [], []
    n = len(pts)
    for i, (x, y) in enumerate(pts):
        t = i / max(1, n - 1)
        if i == 0:
            dx, dy = pts[1][0] - x, pts[1][1] - y
        elif i == n - 1:
            dx, dy = x - pts[i - 1][0], y - pts[i - 1][1]
        else:
            dx, dy = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]
        ln = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / ln, dx / ln
        # 叶宽轮廓：基部窄、1/3 处最宽、尖端收成 0
        prof = math.sin(math.pi * min(1.0, t ** 0.72))
        w = max(0.8, w0 * prof)
        left.append((x + nx * w * 0.5, y + ny * w * 0.5))
        right.append((x - nx * w * 0.5, y - ny * w * 0.5))
    draw.polygon(left + right[::-1], fill=c0 + (255,))
    # 受光半边叠一层偏亮色，让宽叶不成为一块平色
    mid = n // 2
    hl = [(x + (left[i][0] - x) * 0.45, y + (left[i][1] - y) * 0.45) for i, (x, y) in enumerate(pts[: mid + 2])]
    hr = [(x - (right[i][0] - x) * 0.45, y - (right[i][1] - y) * 0.45) for i, (x, y) in enumerate(pts[: mid + 2])]
    if len(hl) >= 2:
        draw.polygon(hl + hr[::-1], fill=c1 + (235,))
    if midrib:
        _draw_stroke(draw, p0, (p1[0] + 1, p1[1] + 1), p2, max(1.2, w0 * 0.14), 0.8,
                     _lerp_col(c1, (224, 228, 150), 0.42), c1, 14)


def _draw_rice_cell(draw, ox, oy, s, rng):
    """稻丛：细密弯叶 + 下垂金绿稻穗。"""
    cx = ox + s * 0.5
    base_y = oy + s - s * 0.035
    # 先画后排深色叶片，建立层次
    for k in range(82):
        depth = k / 81.0
        bx = cx + rng.uniform(-0.16, 0.16) * s
        ang = rng.uniform(-0.62, 0.62)
        lean = rng.uniform(-0.18, 0.18) * s
        length = rng.uniform(0.50, 0.86) * s * (0.88 + 0.12 * depth)
        p0 = (bx, base_y)
        p2 = (bx + math.sin(ang) * length + lean, base_y - math.cos(ang) * length)
        p1 = (bx + math.sin(ang) * length * 0.25 + lean * 0.35, base_y - length * 0.62)
        if depth < 0.38:
            c0, c1 = (44, 84, 26), (86, 128, 38)
        elif depth < 0.78:
            c0, c1 = (58, 102, 30), (132, 168, 56)
        else:
            c0, c1 = (78, 118, 34), (166, 188, 66)
        _draw_stroke(draw, p0, p1, p2, rng.uniform(3.6, 6.4), 1.0, c0, c1, 12)
    # 稻穗：从上部弯出，串上椭圆谷粒
    for _ in range(13):
        bx = cx + rng.uniform(-0.22, 0.22) * s
        h = rng.uniform(0.52, 0.78) * s
        dirx = rng.choice((-1, 1)) * rng.uniform(0.14, 0.34) * s
        top = (bx + dirx, base_y - h)
        midp = (bx + dirx * 0.15, base_y - h * 0.86)
        _draw_stroke(draw, (bx, base_y), midp, top, 2.6, 0.9, (94, 112, 34), (196, 166, 70), 10)
        # 穗粒 7~10 颗，沿下垂方向排列
        for g in range(8):
            t = g / 7.0
            gx = top[0] + dirx * 0.25 * t * t + rng.uniform(-2.0, 2.0)
            gy = top[1] + (0.04 + 0.17 * t) * s
            r = rng.uniform(2.2, 3.6)
            col = _lerp_col((188, 156, 58), (224, 194, 86), t) + (255,)
            draw.ellipse([gx - r * 0.65, gy - r, gx + r * 0.65, gy + r], fill=col)


def _draw_corn_cell(draw, ox, oy, s, rng):
    """玉米：粗秆、宽披针叶、金色果穗与顶部雄穗。"""
    base_y = oy + s - s * 0.03
    for si, relx in enumerate((0.28, 0.50, 0.72)):
        bx = ox + relx * s + rng.uniform(-0.025, 0.025) * s
        h = (0.80 + 0.06 * (si == 1)) * s
        top = (bx + rng.uniform(-0.035, 0.035) * s, base_y - h)
        stalk_c0, stalk_c1 = (44, 86, 28), (98, 142, 48)
        _draw_stroke(draw, (bx, base_y), (bx + rng.uniform(-8, 8), base_y - h * 0.55), top,
                     9.5, 4.2, stalk_c0, stalk_c1, 14)
        # 节环
        for frac in (0.28, 0.48, 0.68):
            ny = base_y - h * frac
            draw.line([(bx - 7, ny), (bx + 7, ny)], fill=(150, 132, 62, 255), width=2)
        # 左右交替宽叶，中下部更茂密
        for li in range(7):
            frac = 0.22 + li * 0.095
            ly = base_y - h * frac
            side = -1 if li % 2 == 0 else 1
            length = rng.uniform(0.26, 0.40) * s * (1.0 - 0.25 * frac)
            p0 = (bx, ly)
            p2 = (bx + side * length, ly - rng.uniform(0.04, 0.16) * s)
            p1 = (bx + side * length * 0.42, ly - rng.uniform(0.14, 0.25) * s)
            c0 = (54, 112, 38) if li < 4 else (72, 136, 48)
            c1 = (94, 156, 62) if li < 4 else (122, 176, 78)
            _draw_leaf(draw, p0, p1, p2, rng.uniform(22, 34), c0, c1)
        # 果穗：1~2 个，金黄籽粒 + 绿色苞叶包被
        for ci in range(2 if si == 1 else 1):
            cy = base_y - h * rng.uniform(0.42, 0.54) - ci * 0.10 * s
            csign = rng.choice((-1, 1))
            ccx = bx + csign * 0.055 * s
            cw, ch = 0.038 * s, 0.105 * s
            draw.ellipse([ccx - cw, cy - ch, ccx + cw, cy + ch], fill=(226, 184, 58, 255))
            # 粒行细纹
            for row in range(-2, 3):
                yy = cy + row * ch * 0.32
                draw.arc([ccx - cw * 0.8, yy - 3, ccx + cw * 0.8, yy + 3], 185, 355,
                         fill=(176, 130, 34, 255), width=1)
            # 苞叶两片
            _draw_leaf(draw, (ccx, cy + ch * 0.95), (ccx + csign * cw * 1.2, cy), (ccx + csign * cw * 0.5, cy - ch * 0.5),
                       cw * 2.0, (74, 132, 46), (108, 162, 64), midrib=False)
        # 顶部雄穗
        for tk in range(5):
            a = (tk - 2) * 0.18 + rng.uniform(-0.05, 0.05)
            tip = (top[0] + math.sin(a) * 0.17 * s, top[1] - math.cos(a) * 0.13 * s)
            _draw_stroke(draw, top, ((top[0] + tip[0]) / 2 + rng.uniform(-4, 4), (top[1] + tip[1]) / 2),
                         tip, 2.6, 0.8, (176, 148, 72), (220, 196, 112), 8)


def _draw_rapeseed_cell(draw, ox, oy, s, rng):
    """油菜：直立分枝绿茎 + 顶部成簇的四瓣亮黄花。"""
    cx = ox + s * 0.5
    base_y = oy + s - s * 0.03
    flower_centers = []
    for k in range(14):
        bx = cx + rng.uniform(-0.26, 0.26) * s
        h = rng.uniform(0.52, 0.82) * s
        top = (bx + rng.uniform(-0.10, 0.10) * s, base_y - h)
        _draw_stroke(draw, (bx, base_y), (bx + rng.uniform(-8, 8), base_y - h * 0.48), top,
                     3.8, 1.3, (52, 96, 32), (116, 152, 62), 12)
        # 茎生叶：窄长、略上举
        for li in range(3):
            ly = base_y - h * rng.uniform(0.18, 0.55)
            side = rng.choice((-1, 1))
            ll = rng.uniform(0.12, 0.20) * s
            _draw_leaf(draw, (bx, ly), (bx + side * ll * 0.45, ly - ll * 0.28),
                       (bx + side * ll, ly - ll * 0.36), 13.0, (58, 112, 42), (102, 154, 58), midrib=False)
        flower_centers.append(top)
        # 每个枝顶 3~5 朵
        for fk in range(rng.randint(3, 5)):
            flower_centers.append((top[0] + rng.uniform(-0.075, 0.075) * s,
                                   top[1] + rng.uniform(-0.065, 0.045) * s))
    # 先铺一层偏暗花影，再画亮黄四瓣花
    for fx, fy in flower_centers:
        for layer in range(2):
            rr = rng.uniform(0.016, 0.026) * s if layer == 0 else rng.uniform(0.011, 0.018) * s
            col = (206, 164, 34, 255) if layer == 0 else (250, 218, 62, 255)
            for p in range(4):
                ang = p * math.pi / 2 + rng.uniform(-0.12, 0.12)
                px = fx + math.cos(ang) * rr * 0.78
                py = fy + math.sin(ang) * rr * 0.78
                draw.ellipse([px - rr * 0.60, py - rr * 0.60, px + rr * 0.60, py + rr * 0.60],
                             fill=col)
            if layer == 1:
                draw.ellipse([fx - rr * 0.28, fy - rr * 0.28, fx + rr * 0.28, fy + rr * 0.28],
                             fill=(190, 138, 26, 255))


def _draw_sugarcane_cell(draw, ox, oy, s, rng):
    """甘蔗：密生带节高秆 + 上部披垂长叶，黄绿与深绿交替。"""
    base_y = oy + s - s * 0.02
    for si in range(6):
        bx = ox + (0.20 + si * 0.12) * s + rng.uniform(-0.025, 0.025) * s
        h = rng.uniform(0.82, 0.95) * s
        top = (bx + rng.uniform(-0.06, 0.06) * s, base_y - h)
        col_mid = (150, 166, 74) if si % 2 == 0 else (120, 152, 64)
        _draw_stroke(draw, (bx, base_y), ((bx + top[0]) / 2, base_y - h * 0.55), top,
                     11.0, 6.0, (88, 112, 42), col_mid, 14)
        # 蔗节
        for frac in (0.2, 0.36, 0.52, 0.68, 0.82):
            ny = base_y - h * frac
            x_at = bx + (top[0] - bx) * frac
            draw.line([(x_at - 7, ny), (x_at + 7, ny)], fill=(196, 182, 104, 255), width=2)
        # 长叶：从上部抽出，先上举再外垂
        for li in range(6):
            frac = 0.40 + li * 0.095
            ly = base_y - h * frac
            lx = bx + (top[0] - bx) * frac
            side = -1 if li % 2 == 0 else 1
            length = rng.uniform(0.26, 0.42) * s
            p0 = (lx, ly)
            p1 = (lx + side * length * 0.35, ly - rng.uniform(0.12, 0.22) * s)
            p2 = (lx + side * length, ly + rng.uniform(-0.02, 0.08) * s)
            c0 = (64, 122, 42) if li < 3 else (82, 142, 50)
            c1 = (108, 164, 68) if li < 3 else (136, 186, 82)
            _draw_leaf(draw, p0, p1, p2, rng.uniform(13, 19), c0, c1, midrib=True)


def make_crop_atlas(kind: str) -> tuple[Image.Image, dict]:
    """生成 4×4 作物图集（1024²，透明底）；内部 2048² 超采样后 LANCZOS 缩回。"""
    ss = 2
    out_size = 1024
    grid = 4
    canvas_size = out_size * ss
    cell = canvas_size // grid
    atlas = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(atlas)
    seed_base = {"rice": 61801, "corn": 61802, "rapeseed": 61803, "sugarcane": 61804}[kind]
    for gy in range(grid):
        for gx in range(grid):
            rng = random.Random(seed_base * 100 + gy * grid + gx)
            ox, oy = gx * cell, gy * cell
            # 各细胞独立裁剪：先画到临时透明层再贴回，防止长叶越格污染相邻变体
            tmp = Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
            td = ImageDraw.Draw(tmp)
            if kind == "rice":
                _draw_rice_cell(td, 0, 0, cell, rng)
            elif kind == "corn":
                _draw_corn_cell(td, 0, 0, cell, rng)
            elif kind == "rapeseed":
                _draw_rapeseed_cell(td, 0, 0, cell, rng)
            elif kind == "sugarcane":
                _draw_sugarcane_cell(td, 0, 0, cell, rng)
            atlas.alpha_composite(tmp, (ox, oy))
    img = atlas.resize((out_size, out_size), Image.LANCZOS)
    # 统计平均色（供报告与材质校验）
    arr = np.asarray(img, np.float32)
    op = arr[arr[..., 3] > 128][:, :3]
    avg = [round(float(x), 1) for x in op.mean(axis=0)] if len(op) else [0, 0, 0]
    stats = {"size": out_size, "opaque_ratio": round(float((arr[..., 3] > 128).mean()), 3), "avg_rgb": avg}
    return img, stats


# ---------------------------------------------------------------------------
# 可无缝平铺的地表/水面材质
# ---------------------------------------------------------------------------
def _periodic_noise(size: int, seed: int, comps: int = 14, fmax: int = 8):
    """整数频率正弦叠加的周期噪声，首尾天然无缝。"""
    rng = np.random.default_rng(seed)
    u, v = np.mgrid[0:size, 0:size].astype(np.float32) / float(size)
    acc = np.zeros((size, size), np.float32)
    for _ in range(comps):
        fu = int(rng.integers(1, fmax + 1))
        fv = int(rng.integers(1, fmax + 1))
        ph = float(rng.uniform(0, 2 * math.pi))
        amp = float(rng.uniform(0.45, 1.0))
        acc += amp * np.sin(2 * math.pi * (fu * u + fv * v) + ph)
    return acc / (np.abs(acc).max() + 1e-6)


def _normal_from_height(height: np.ndarray, strength: float) -> Image.Image:
    """由周期高度场中心差分求法线，环绕边界保持平铺无缝。"""
    gx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5
    gy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5
    nx, ny, nz = -gx * strength, gy * strength, np.ones_like(gx)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx, ny, nz = nx / ln, ny / ln, nz / ln
    arr = np.stack([(nx * 0.5 + 0.5) * 255.0, (ny * 0.5 + 0.5) * 255.0,
                    (nz * 0.5 + 0.5) * 255.0], axis=2)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def make_farm_soil(size: int = 1024):
    """翻耕旱地土：深褐土垄沟 + 碎土块；【R619-M1 材质优先】默认 512→1024 提升近景细节。"""
    u, v = np.mgrid[0:size, 0:size].astype(np.float32) / float(size)
    # 横向垄沟：周期整数波数，叠加轻微蛇形弯曲
    furrow = np.sin(2 * math.pi * (7 * v + 0.16 * np.sin(2 * math.pi * 2 * u) + 0.07 * np.sin(2 * math.pi * 4 * u)))
    coarse = _periodic_noise(size, 61811, comps=16, fmax=7)
    fine = _periodic_noise(size, 61812, comps=22, fmax=22)
    light = 0.50 + 0.20 * furrow + 0.22 * coarse + 0.08 * fine
    dark_col = np.array([58.0, 39.0, 25.0], np.float32)
    light_col = np.array([154.0, 112.0, 72.0], np.float32)
    col = dark_col[None, None, :] + (light_col - dark_col)[None, None, :] * np.clip(light, 0, 1)[..., None]
    # 少量浅色小石子/干秸秆碎屑，打破大面积纯色
    rng = np.random.default_rng(61813)
    speck = rng.random((size, size)) > 0.997
    col[speck] = np.array([186.0, 160.0, 112.0], np.float32)
    albedo = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), "RGB")
    height = 0.55 * furrow + 0.26 * coarse + 0.10 * fine
    normal = _normal_from_height(height, 7.5)
    return albedo, normal


def make_paddy_mud(size: int = 1024):
    """水田湿泥：深青褐湿泥 + 苔绿斑块 + 细裂纹；【R619-M1】默认 512→1024。"""
    u, v = np.mgrid[0:size, 0:size].astype(np.float32) / float(size)
    coarse = _periodic_noise(size, 61821, comps=14, fmax=6)
    fine = _periodic_noise(size, 61822, comps=20, fmax=20)
    # 裂纹：两组错位正弦脊线的交线压暗
    r1 = np.abs(np.sin(2 * math.pi * (4 * u + 2 * v) + 0.45 * coarse))
    r2 = np.abs(np.sin(2 * math.pi * (2 * u - 4 * v) + 0.55 * coarse))
    crack = np.exp(-((r1 / 0.10) ** 2)) + np.exp(-((r2 / 0.10) ** 2))
    crack = np.clip(crack, 0, 1)
    base = np.array([62.0, 53.0, 38.0], np.float32)
    wet = np.array([38.0, 34.0, 25.0], np.float32)
    moss = np.array([66.0, 86.0, 42.0], np.float32)
    mix = 0.5 + 0.5 * coarse
    col = wet[None, None, :] + (base - wet)[None, None, :] * mix[..., None]
    moss_mask = np.clip((coarse - 0.25) * 1.6, 0, 1)[..., None]
    col = col * (1.0 - 0.55 * moss_mask) + moss * (0.55 * moss_mask)
    col = col * (1.0 - 0.24 * crack[..., None]) + fine[..., None] * 5.0
    # 零星稻茬短杆
    rng = np.random.default_rng(61823)
    for _ in range(160):
        x = int(rng.integers(2, size - 2))
        y = int(rng.integers(2, size - 2))
        col[y:y + 2, x:x + 1] = np.array([148.0, 126.0, 66.0], np.float32)
    albedo = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), "RGB")
    height = 0.35 * coarse - 0.45 * crack + 0.10 * fine
    normal = _normal_from_height(height, 10.0)
    return albedo, normal


def make_paddy_levee(size: int = 1024):
    """草埂：黄绿草皮 + 露土；【R619-M1】默认 512→1024。"""
    u, v = np.mgrid[0:size, 0:size].astype(np.float32) / float(size)
    coarse = _periodic_noise(size, 61831, comps=14, fmax=6)
    fine = _periodic_noise(size, 61832, comps=24, fmax=26)
    # 草丝走向：竖向为主的短周期纹理
    blades = np.sin(2 * math.pi * (18 * u + 0.8 * coarse) + 1.9 * fine)
    light = 0.52 + 0.20 * coarse + 0.16 * fine + 0.12 * blades
    dirt = np.array([118.0, 92.0, 58.0], np.float32)
    grass_d = np.array([62.0, 87.0, 36.0], np.float32)
    grass_l = np.array([145.0, 160.0, 72.0], np.float32)
    # 大尺度噪声决定哪一块露土
    soil_mask = np.clip((0.50 - coarse) * 2.2, 0, 1)[..., None]
    grass_col = grass_d[None, None, :] + (grass_l - grass_d)[None, None, :] * np.clip(light, 0, 1)[..., None]
    col = grass_col * (1.0 - 0.55 * soil_mask) + dirt * (0.55 * soil_mask)
    albedo = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), "RGB")
    height = 0.40 * fine + 0.24 * coarse + 0.15 * blades
    normal = _normal_from_height(height, 8.5)
    return albedo, normal


def make_paddy_water(size: int = 1024):
    """水田浅水：青绿浑浊水面 + 天空反光波纹 + 法线；【R619-M1】默认 512→1024。"""
    u, v = np.mgrid[0:size, 0:size].astype(np.float32) / float(size)
    coarse = _periodic_noise(size, 61841, comps=12, fmax=5)
    ripple = np.sin(2 * math.pi * (5 * v + 0.45 * np.sin(2 * math.pi * 2 * u) + 0.25 * coarse))
    ripple2 = np.sin(2 * math.pi * (11 * v - 2 * u + 0.35 * coarse))
    glint = np.clip(ripple * 0.65 + ripple2 * 0.35, 0, 1) ** 2.2
    deep = np.array([26.0, 62.0, 60.0], np.float32)
    teal = np.array([52.0, 104.0, 92.0], np.float32)
    sky = np.array([168.0, 198.0, 188.0], np.float32)
    base_mix = np.clip(0.45 + 0.35 * coarse + 0.2 * ripple, 0, 1)[..., None]
    col = deep[None, None, :] + (teal - deep)[None, None, :] * base_mix
    # 反光集中在波峰细线，别糊成整片白
    gl = (glint * 0.50)[..., None]
    col = col * (1 - gl) + sky * gl
    # 零星亮斑
    rng = np.random.default_rng(61842)
    streak = rng.random((size, size)) > 0.996
    col[streak] = np.array([208.0, 224.0, 214.0], np.float32)
    albedo = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), "RGB")
    height = 0.50 * ripple + 0.25 * ripple2 + 0.15 * coarse
    normal = _normal_from_height(height, 13.0)
    return albedo, normal


# ---------------------------------------------------------------------------
# VMT 文本
# ---------------------------------------------------------------------------
def crop_vmt(cfg: dict, color2: str) -> str:
    """透明面片作物 VMT：沿用 L4D2 官方 tree_include_small 的风摆，开启 alphatest/nocull。"""
    mat = cfg["mat"]
    return "\n".join([
        "patch",
        "{",
        'include "materials/models/props_foliage/tree_include_small.vmt"',
        "insert",
        "{",
        f'\t"$baseTexture" "models/props_foliage/{mat}"',
        f'\t"$color2" "[{color2}]"',
        '\t"$alphatest" "1"',
        '\t"$nocull" "1"',
        '\t"$model" "1"',
        '\t"$FlashlightNoLambert" "1"',
        '\t"$AlphaTestReference" "0.25"',
        '\t"$vertexfog" "1"',
        '\t"%keywords" "l4d2,farm,crop"',
        f'\t"$treeSwayHeight" "{cfg["sway_h"]}"',
        f'\t"$treeSwayRadius" "{cfg["sway_r"]}"',
        '\t"$treeSwayStartHeight" "0.72"',
        '\t"$treeSwayStartRadius" "0.20"',
        '\t"$treeSwaySpeedHighWindMultiplier" "1.25"',
        f'\t"$treeSwayStrength" "{cfg["sway_s"]}"',
        '\t"$treeSwaySpeed" "0.62"',
        '\t"$treeSwayScrumbleSpeed" "3.25"',
        '\t"$treeSwayScrumbleStrength" "0.035"',
        '\t"$treeSwayScrumbleFrequency" "91.8"',
        "}",
        "}",
        "",
    ])


GROUND_VMTS = {
    "farm_soil": """LightmappedGeneric
{
\t"$basetexture" "coord2map/farm_soil"
\t"$bumpmap" "coord2map/farm_soil_normal"
\t"$surfaceprop" "dirt"
\t"$phong" "1"
\t"$phongexponent" "18"
\t"$phongboost" "0.08"
\t"$phongtint" "[0.62 0.50 0.38]"
\t"%keywords" "l4d2,farm,soil"
}
""",
    "paddy_mud": """LightmappedGeneric
{
\t"$basetexture" "coord2map/paddy_mud"
\t"$bumpmap" "coord2map/paddy_mud_normal"
\t"$surfaceprop" "dirt"
\t"$phong" "1"
\t"$phongexponent" "28"
\t"$phongboost" "0.16"
\t"$phongtint" "[0.56 0.58 0.48]"
\t"%keywords" "l4d2,farm,paddy"
}
""",
    "paddy_levee": """LightmappedGeneric
{
\t"$basetexture" "coord2map/paddy_levee"
\t"$bumpmap" "coord2map/paddy_levee_normal"
\t"$surfaceprop" "grass"
\t"$phong" "1"
\t"$phongexponent" "16"
\t"$phongboost" "0.06"
\t"$phongtint" "[0.50 0.56 0.38]"
\t"%keywords" "l4d2,farm,paddy,levee"
}
""",
    "paddy_water": """LightmappedGeneric
{
\t"$basetexture" "coord2map/paddy_water"
\t"$bumpmap" "coord2map/paddy_water_normal"
\t"$surfaceprop" "water"
\t"$phong" "1"
\t"$phongexponent" "96"
\t"$phongboost" "0.55"
\t"$phongtint" "[0.72 0.88 0.84]"
\t"$phongfresnelranges" "[0.05 0.25 0.60]"
\t"%keywords" "l4d2,farm,paddy,water"
}
""",
}


# ---------------------------------------------------------------------------
# SMD / QC / studiomdl
# ---------------------------------------------------------------------------
def _build_smd(crop: str, cfg: dict) -> str:
    """生成 4×4 十字面片作物模型的 SMD 文本（每丛 3~4 个交叉面，材质统一）。"""
    n = cfg["grid"]
    step = cfg["step"]
    planes = cfg["planes"]
    cw = cfg["card_w"]
    ch = cfg["height"]
    mat = cfg["mat"]
    # 【R619-M3】图集真实格数按作物配置（小麦源图是 2×2，其余程序化图集是 4×4）；
    # 旧代码写死 4×4 会把 2×2 小麦图集切错位，产生不透明直角卡片。
    ag = int(cfg.get("atlas_grid", 4))
    cell_mod = ag * ag
    rng = random.Random(618 + sum(ord(c) for c in crop))
    lines = ["version 1", "nodes", '0 "root" -1', "end", "skeleton", "time 0",
             "0 0 0 0 0 0 0", "end", "triangles"]
    half = (n - 1) / 2.0
    for gy in range(n):
        for gx in range(n):
            cx = (gx - half) * step + rng.uniform(-8.0, 8.0)
            cy = (gy - half) * step + rng.uniform(-8.0, 8.0)
            cell = (gy * n + gx) % cell_mod
            u0 = (cell % ag) / float(ag) + 0.004
            u1 = (cell % ag + 1) / float(ag) - 0.004
            v0 = (cell // ag) / float(ag) + 0.004
            v1 = (cell // ag + 1) / float(ag) - 0.004
            h = ch * rng.uniform(0.88, 1.08)
            w = cw * rng.uniform(0.92, 1.08)
            for pi in range(planes):
                ang = (pi / planes) * math.pi + rng.uniform(-0.10, 0.10)
                dx, dy = math.cos(ang), math.sin(ang)
                nx, ny = dy, -dx
                p0 = (cx - dx * w * 0.5, cy - dy * w * 0.5, 0.0)
                p1 = (cx + dx * w * 0.5, cy + dy * w * 0.5, 0.0)
                p2 = (p1[0], p1[1], h)
                p3 = (p0[0], p0[1], h)
                # 面朝法线（$nocull 1 双面可见，方向只影响受光微差）
                # 【R619-M1 实拍修正】引擎对 SMD 的 V 轴按“0=贴图底边”采样：
                # 原先地面配 v1、顶端配 v0 导致整株上下颠倒（油菜花冠埋到地面、绿叶盖顶；
                # 水稻只见绿叶不见稻穗）。改为地面 v0、顶端 v1，花冠/麦穗才在顶部。
                for tri in ([(p0, u0, v0), (p1, u1, v0), (p2, u1, v1)],
                            [(p0, u0, v0), (p2, u1, v1), (p3, u0, v1)]):
                    lines.append(mat)
                    for p, u, v in tri:
                        lines.append("0 %.4f %.4f %.4f %.4f %.4f %.4f %.4f %.4f" %
                                     (p[0], p[1], p[2], nx, ny, 0.0, u, v))
    lines.append("end")
    return "\n".join(lines) + "\n"


def _build_qc(cfg: dict) -> str:
    """生成静态作物 QC：$staticprop 无碰撞，按枝干无风摆碰撞处理。"""
    return "\n".join([
        f'$modelname "props_foliage/{cfg["model"]}.mdl"',
        "$staticprop",
        '$surfaceprop "grass"',
        '$cdmaterials "models/props_foliage/"',
        f'$body "studio" "{cfg["model"]}.smd"',
        f'$sequence "idle" {{ "{cfg["model"]}.smd" fps 1 }}',
        "",
    ])


def compile_crops(game_root: Path, stage: Path, force: bool) -> dict:
    """优先从仓库复制 5 套作物模型，仓库缺失才调用 studiomdl 编译，并复制到生成缓存区。"""
    studiomdl = game_root / "bin" / "studiomdl.exe"
    l4d_game = game_root / "left4dead2"
    GEN_MODELS.mkdir(parents=True, exist_ok=True)
    stage_model_dir = stage / "models" / "props_foliage"
    stage_model_dir.mkdir(parents=True, exist_ok=True)
    results = {}
    for crop, cfg in CROPS.items():
        names = [f'{cfg["model"]}.{ext}' for ext in MODEL_EXTS]
        dst_targets = [GEN_MODELS / nm for nm in names]
        game_targets = [l4d_game / "models" / "props_foliage" / nm for nm in names]
        repo_targets = [REPO_MODELS / nm for nm in names]
        # 【R637】仓库真源优先：仓库已有完整三件套时直接复制到生成缓存与游戏 loose，
        # 不调用 studiomdl，也不要求宿主机安装/存在 bin\studiomdl.exe（干净克隆可复现）。
        if (not force) and all(p.exists() for p in repo_targets):
            for src, dst, game_dst in zip(repo_targets, dst_targets, game_targets):
                dst.parent.mkdir(parents=True, exist_ok=True)
                game_dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
                shutil.copy2(src, game_dst)
            results[crop] = {"model": cfg["model"], "skipped": True, "source": "repo"}
            continue
        # 已存在且非 --force 时跳过，保证重复生成秒级完成（仓库缺失时的旧缓存回退）。
        if (not force) and all(p.exists() for p in dst_targets + game_targets):
            results[crop] = {"model": cfg["model"], "skipped": True, "source": "generated"}
            continue
        workdir = stage / "qc" / crop
        workdir.mkdir(parents=True, exist_ok=True)
        # 【R637】仅仓库模型不全、确实需要现编译时才检查 studiomdl。
        if not studiomdl.exists():
            raise FileNotFoundError(f"找不到 studiomdl：{studiomdl}")
        smd_path = workdir / f'{cfg["model"]}.smd'
        qc_path = workdir / f'{cfg["model"]}.qc'
        smd_path.write_text(_build_smd(crop, cfg), encoding="ascii", newline="\n")
        qc_path.write_text(_build_qc(cfg), encoding="utf-8", newline="\n")
        cmd = [str(studiomdl), "-nop4", "-verbose", "-game", str(l4d_game), str(qc_path)]
        proc = subprocess.run(cmd, cwd=str(workdir), capture_output=True, text=True)
        log_text = (proc.stdout or "") + "\n" + (proc.stderr or "")
        log_path = workdir / f'{cfg["model"]}_studiomdl.log'
        log_path.write_text(log_text, encoding="utf-8", errors="ignore")
        err_lines = [ln for ln in log_text.splitlines() if ln.strip().lower().startswith("error")]
        if proc.returncode != 0 or err_lines:
            raise RuntimeError(f'studiomdl 编译失败 {cfg["model"]}: rc={proc.returncode} errors={len(err_lines)}\n{log_text[-1200:]}')
        for nm in names:
            src = l4d_game / "models" / "props_foliage" / nm
            if not src.exists():
                raise FileNotFoundError(f"studiomdl 未生成：{src}")
            shutil.copy2(src, GEN_MODELS / nm)
        results[crop] = {"model": cfg["model"], "skipped": False, "tris": cfg["grid"] * cfg["grid"] * cfg["planes"] * 2}
    return results


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------
def main() -> int:
    ap = argparse.ArgumentParser(description="R618 田类作物与地表材质生成器")
    ap.add_argument("--game", default=str(GAME_DEFAULT), help="L4D2 安装根目录")
    ap.add_argument("--stage", default=str(STAGE_DEFAULT), help="重型临时与预览输出目录（D 盘）")
    ap.add_argument("--force", action="store_true", help="强制重建全部 VTF/模型")
    ap.add_argument("--no-models", action="store_true", help="只生成材质，不编译模型（调试用）")
    args = ap.parse_args()

    game_root = Path(args.game)
    l4d_game = game_root / "left4dead2"
    stage = Path(args.stage)
    stage.mkdir(parents=True, exist_ok=True)
    for d in (REPO_MAT_GENERIC, REPO_MAT_CROPS, GEN_MAT_GENERIC, GEN_MAT_CROPS, GEN_PREVIEW):
        d.mkdir(parents=True, exist_ok=True)
    game_mat_generic = l4d_game / "materials" / "coord2map"
    game_mat_crops = l4d_game / "materials" / "models" / "props_foliage"
    game_mat_generic.mkdir(parents=True, exist_ok=True)
    game_mat_crops.mkdir(parents=True, exist_ok=True)

    manifest = {"materials": {}, "models": {}, "previews": {}}

    # 1) 金色小麦图集 + VMT/VTF
    wheat_img, wheat_stats = make_wheat_atlas()
    wheat_img.save(GEN_PREVIEW / "atlas_wheat_golden_rgba.png")
    bg = Image.new("RGBA", wheat_img.size, (92, 112, 86, 255))
    Image.alpha_composite(bg, wheat_img).convert("RGB").resize((768, 768), Image.LANCZOS).save(
        GEN_PREVIEW / "atlas_wheat_golden_preview.jpg", quality=92)
    wheat_cfg = CROPS["wheat"]
    # 小麦用暖金色染色，但不再超 1.0：R619-M1 实拍在晨光下整片过曝（俯拍 36% 像素任一道>250），
# 降到 0.88 档仍比旧版 [0.46 0.42 0.31] 亮近一倍，保留金色同时压住高光溢出。
    wheat_vmt = crop_vmt(wheat_cfg, "0.88 0.82 0.68")
    for d in (REPO_MAT_CROPS, GEN_MAT_CROPS, game_mat_crops):
        (d / f"{wheat_cfg['mat']}.vmt").write_text(wheat_vmt, encoding="utf-8")
    wheat_vtf = GEN_MAT_CROPS / f"{wheat_cfg['mat']}.vtf"
    write_vtf_rgba(wheat_vtf, wheat_img)
    shutil.copy2(wheat_vtf, game_mat_crops / wheat_vtf.name)
    manifest["materials"]["models/props_foliage/" + wheat_cfg["mat"]] = {
        "stats": wheat_stats, "md5_vtf": md5_file(wheat_vtf), "size": list(wheat_img.size),
    }

    # 2) 其余 4 种作物图集
    crop_colors = {
        "rice": "1.00 1.00 0.96",
        "corn": "1.00 1.00 0.96",
        # 油菜花冠修正朝上后高光明显溢出（俯拍 45% 像素任一道>250），降染色到 0.82 档压住过曝
        "rapeseed": "0.82 0.78 0.64",
        "sugarcane": "1.00 1.00 0.96",
    }
    for crop in ("rice", "corn", "rapeseed", "sugarcane"):
        cfg = CROPS[crop]
        img, stats = make_crop_atlas(crop)
        img.save(GEN_PREVIEW / f"atlas_{crop}_rgba.png")
        bg = Image.new("RGBA", img.size, (92, 112, 86, 255))
        Image.alpha_composite(bg, img).convert("RGB").resize((768, 768), Image.LANCZOS).save(
            GEN_PREVIEW / f"atlas_{crop}_preview.jpg", quality=92)
        vmt_text = crop_vmt(cfg, crop_colors[crop])
        for d in (REPO_MAT_CROPS, GEN_MAT_CROPS, game_mat_crops):
            (d / f"{cfg['mat']}.vmt").write_text(vmt_text, encoding="utf-8")
        vtf_path = GEN_MAT_CROPS / f"{cfg['mat']}.vtf"
        write_vtf_rgba(vtf_path, img)
        shutil.copy2(vtf_path, game_mat_crops / vtf_path.name)
        manifest["materials"]["models/props_foliage/" + cfg["mat"]] = {
            "stats": stats, "md5_vtf": md5_file(vtf_path), "size": list(img.size),
        }

    # 3) 地面/水面材质（4 组：反照率 + 法线）
    ground_makers = {
        "farm_soil": make_farm_soil,
        "paddy_mud": make_paddy_mud,
        "paddy_levee": make_paddy_levee,
        "paddy_water": make_paddy_water,
    }
    for name, maker in ground_makers.items():
        albedo, normal = maker()
        albedo_path = GEN_MAT_GENERIC / f"{name}.vtf"
        normal_path = GEN_MAT_GENERIC / f"{name}_normal.vtf"
        write_vtf_bgr(albedo_path, albedo, normal=False)
        write_vtf_bgr(normal_path, normal, normal=True)
        vmt_text = GROUND_VMTS[name]
        for d in (REPO_MAT_GENERIC, GEN_MAT_GENERIC, game_mat_generic):
            (d / f"{name}.vmt").write_text(vmt_text, encoding="utf-8")
        for p in (albedo_path, normal_path):
            shutil.copy2(p, game_mat_generic / p.name)
        # 预览：2×2 无缝拼接 + 法线小图
        tile = Image.new("RGB", (albedo.width * 2, albedo.height * 2))
        for ty in range(2):
            for tx in range(2):
                tile.paste(albedo, (tx * albedo.width, ty * albedo.height))
        tile.resize((512, 512), Image.LANCZOS).save(GEN_PREVIEW / f"tile_{name}_2x2.jpg", quality=92)
        normal.resize((256, 256), Image.LANCZOS).save(GEN_PREVIEW / f"normal_{name}.png")
        arr = np.asarray(albedo, np.float32)
        manifest["materials"]["coord2map/" + name] = {
            "avg_rgb": [round(float(x), 1) for x in arr.reshape(-1, 3).mean(axis=0)],
            "md5_vtf": md5_file(albedo_path), "size": list(albedo.size),
        }

    # 4) 模型编译
    if not args.no_models:
        manifest["models"] = compile_crops(game_root, stage, args.force)
    else:
        manifest["models"] = {"skipped_all": True}

    # 5) 清单落盘（生成目录 + 工作盘），方便报告与 coord2map 校验
    import json
    text = json.dumps(manifest, ensure_ascii=False, indent=2)
    (GEN_PREVIEW / "r618_farm_assets_manifest.json").write_text(text, encoding="utf-8")
    (stage / "r618_farm_assets_manifest.json").write_text(text, encoding="utf-8")

    print("[R618] 金色小麦图集:", wheat_stats)
    for k, v in manifest["materials"].items():
        print(f"  MAT {k}: {v.get('stats', {}).get('avg_rgb', v.get('avg_rgb'))}")
    print("[R618] 模型:", manifest["models"])
    print("[R618] 输出: repo materials/ + tool/generated/ + game loose; preview ->", GEN_PREVIEW)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())