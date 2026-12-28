# -*- coding: utf-8 -*-
"""生成八类三关战役的 L4D2 加载画面海报（VTF/VMT）——R668 修复条纹占位（全中文注释）。

背景（R668 实机复现）：
  自定义战役 mission 文件未写 `"poster"` 块时，L4D2 加载画面回退到 3D 实时渲染背景，
  在本机 Windows + 窗口化 1280x720 下会稳定出现水平/垂直条纹占位（R667/R668 截图）。
  给 mission 写 `poster` 并随包提供 `materials/vgui/LoadingScreen_<Type>.{vmt,vtf}`
  + `_widescreen` 变体（`fullscreen 1`）后，加载画面显示为干净的全屏海报，条纹消失。

用法：
  python tool/make_loading_posters.py            # 生成全部类型到仓库 materials/vgui
  python tool/make_loading_posters.py highrise   # 只生成指定类型

产物（每类型 4 个文件）：
  materials/vgui/LoadingScreen_<Type>.vmt/.vtf
  materials/vgui/LoadingScreen_<Type>_widescreen.vmt/.vtf
均按 1024x1024 DXT1（格式 13，与官方 loadingscreen_*.vtf 同口径，单张约 0.7MB）。
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from srctools.vtf import VTF, ImageFormats, VTFFlags

WORK = Path(__file__).resolve().parent.parent
REPO_VGUI = WORK / "materials" / "vgui"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_REG = r"C:\Windows\Fonts\msyh.ttc"

# 类型 -> 标题、英文副标题、点缀色（与各类型主题呼应）
THEMES = {
    "highrise": ("高 楼 · 夜 城", "HIGH RISE CAMPAIGN", (246, 214, 140), (150, 200, 255)),
    "metro":    ("地 铁 · 深 站", "METRO CAMPAIGN", (255, 190, 120), (120, 225, 255)),
    "island":   ("海 岛 · 登 岸", "ISLAND CAMPAIGN", (250, 226, 170), (120, 230, 200)),
    "wheat":    ("田 野 · 暮 色", "WHEAT CAMPAIGN", (255, 222, 130), (190, 230, 140)),
    "maze":     ("迷 宫 · 暗 廊", "MAZE CAMPAIGN", (240, 170, 210), (200, 150, 255)),
    "bridge":   ("大 桥 · 断 口", "BRIDGE CAMPAIGN", (255, 170, 140), (255, 205, 150)),
    "cruise":   ("邮 轮 · 夜 航", "CRUISE CAMPAIGN", (160, 225, 255), (255, 200, 140)),
    "skyisle":  ("天 空 岛 · 台 地", "SKY ISLE CAMPAIGN", (205, 190, 255), (170, 225, 255)),
    # 【R668】NAV 生成器 loose 单图跑图时使用的通用海报（不指代具体战役类型）
    "doubao":   ("L4D2 · 三 关 战 役", "DOUBAO MAPGEN CAMPAIGN", (246, 214, 140), (150, 200, 255)),
}


def load_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    """加载中文字体，失败时退回默认字体。"""
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def draw_poster(type_key: str) -> Image.Image:
    """绘制 1024x1024 不透明主题海报（夜景城市剪影 + 类型标题）。"""
    title, subtitle, accent, accent2 = THEMES[type_key]
    size = 1024
    rng = random.Random(hash(type_key) & 0xFFFF)
    # 按类型微调夜空底色，避免八套海报完全雷同
    palettes = {
        "highrise": ((7, 12, 22), (41, 41, 56)),
        "metro": ((6, 10, 18), (36, 33, 46)),
        "island": ((8, 18, 24), (36, 50, 50)),
        "wheat": ((16, 15, 10), (62, 50, 32)),
        "maze": ((12, 8, 20), (44, 32, 54)),
        "bridge": ((15, 10, 12), (54, 38, 36)),
        "cruise": ((5, 12, 24), (34, 44, 60)),
        "skyisle": ((10, 10, 24), (42, 40, 64)),
        "doubao": ((8, 12, 22), (40, 42, 58)),
    }
    top_col, bottom_col = palettes[type_key]
    img = Image.new("RGB", (size, size), top_col)
    d = ImageDraw.Draw(img)
    for y in range(size):
        t = y / (size - 1)
        col = tuple(int(top_col[i] + (bottom_col[i] - top_col[i]) * t) for i in range(3))
        d.line([(0, y), (size, y)], fill=col)

    # 光晕雨雾（颜色跟随主题点缀色）
    glow = Image.new("RGB", (size, size), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((140, 420, 900, 980), fill=tuple(int(c * 0.22) for c in accent))
    glow = glow.filter(ImageFilter.GaussianBlur(85))
    img = Image.blend(img, Image.blend(img, glow, 0.32), 0.85)
    d = ImageDraw.Draw(img)

    # 三层城市剪影 + 窗灯
    layers = [
        (120, 215, tuple(int(c * 0.78) for c in top_col), 0.50),
        (230, 330, tuple(int(c * 0.48) for c in top_col), 0.42),
        (350, 470, tuple(max(0, int(c * 0.28)) for c in top_col), 0.36),
    ]
    for base_y, max_h, col, win_density in layers:
        x = -30
        while x < size + 20:
            w = rng.randint(46, 105)
            h = rng.randint(max(70, max_h // 2), max_h)
            top = size - base_y - h
            d.rectangle((x, top, x + w, size), fill=col)
            if rng.random() < 0.35:
                d.rectangle((x + w * 0.35, top - rng.randint(10, 26), x + w * 0.65, top), fill=col)
            for wy in range(top + 18, size - 40, 20):
                for wx in range(x + 10, x + w - 8, 18):
                    if rng.random() < win_density * 0.55:
                        tone = rng.choice([accent, accent2, (255, 236, 190), (255, 170, 96)])
                        d.rectangle((wx, wy, wx + 8, wy + 10), fill=tone)
            x += w + rng.randint(4, 16)

    # 底部街道与暗角
    d.polygon([(0, 900), (size, 900), (size, size), (0, size)], fill=(5, 7, 12))
    for i in range(8):
        x = 90 + i * 115
        d.line([(x, 904), (x - 70 + i * 16, size)], fill=(30, 28, 25), width=3)
    vignette = Image.new("L", (size, size), 0)
    vd = ImageDraw.Draw(vignette)
    vd.ellipse((80, 30, 944, 960), fill=255)
    vignette = vignette.filter(ImageFilter.GaussianBlur(120))
    img = Image.composite(img, Image.new("RGB", (size, size), (0, 0, 0)), vignette)
    d = ImageDraw.Draw(img)

    # 标题与副标题居中排布，宽屏裁切也安全
    f_big = load_font(FONT_BOLD, 110 if len(title) <= 8 else 92)
    f_mid = load_font(FONT_BOLD, 40)
    f_small = load_font(FONT_REG, 28)
    tip = "三关战役  ·  LEFT 4 DEAD 2"
    for text, f, y, fill in [(title, f_big, 150, accent), (subtitle, f_mid, 306, accent2), (tip, f_small, 842, (236, 232, 220))]:
        box = d.textbbox((0, 0), text, font=f)
        tw = box[2] - box[0]
        x = (size - tw) // 2
        for ox, oy in [(-3, 0), (3, 0), (0, -3), (0, 3), (0, 5)]:
            d.text((x + ox, y + oy), text, font=f, fill=(0, 0, 0))
        d.text((x, y), text, font=f, fill=fill)
    d.line([(240, 126), (784, 126)], fill=accent, width=3)
    d.line([(240, 288), (784, 288)], fill=tuple(int(c * 0.62) for c in accent2), width=2)
    return img


def write_vtf(path: Path, img: Image.Image) -> None:
    """写 DXT1 VTF 7.4（自动带完整 mip 链，单张约 0.7MB，与官方加载海报同规格）。"""
    w, h = img.size
    vtf = VTF(w, h, version=(7, 4), flags=VTFFlags(0), fmt=ImageFormats.DXT1)
    frame = vtf.get()
    frame.copy_from(img.convert("RGBA").tobytes(), ImageFormats.RGBA8888)
    vtf.compute_mipmaps()
    with open(path, "wb") as f:
        vtf.save(f)


def write_vmt(path: Path, tex: str) -> None:
    """写 VGUI 加载海报 VMT（与官方 loadingscreen_*.vmt 键值结构一致）。"""
    text = (
        '"UnlitGeneric"\n{\n'
        '\t"$translucent" "1"\n'
        f'\t"$basetexture" "VGUI\\{tex}"\n'
        '\t"$vertexcolor" "1"\n'
        '\t"$vertexalpha" "1"\n'
        '\t"$no_fullbright" "1"\n'
        '\t"$ignorez" "1"\n'
        '\t"$additive" "0"\n'
        '}\n'
    )
    path.write_text(text, encoding="utf-8", newline="\r\n")


def main() -> None:
    """命令行入口：无参数生成全部八类，或按参数生成指定类型。"""
    REPO_VGUI.mkdir(parents=True, exist_ok=True)
    keys = sys.argv[1:] or list(THEMES)
    for key in keys:
        if key not in THEMES:
            raise SystemExit(f"未知类型：{key}")
        img = draw_poster(key)
        type_cap = key[:1].upper() + key[1:]
        for suffix in ("", "_widescreen"):
            name = f"LoadingScreen_{type_cap}{suffix}"
            vtf = REPO_VGUI / f"{name}.vtf"
            vmt = REPO_VGUI / f"{name}.vmt"
            write_vtf(vtf, img)
            write_vmt(vmt, name)
            print("WROTE", vtf, vtf.stat().st_size, vmt, vmt.stat().st_size)


if __name__ == "__main__":
    main()