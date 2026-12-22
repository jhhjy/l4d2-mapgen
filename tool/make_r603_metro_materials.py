# -*- coding: utf-8 -*-
"""
R603 地铁 W1 材质生成器（站厅白瓷砖 / 站台防滑砖 / 吊顶铝板 / 灯槽 /
隧道管片 / 可读站名·导向·线路色·线网图·海报）
=====================================================================
产物：
  1) 平铺材质（LightmappedGeneric + 法线贴图，512×512 BGR888）：
     coord2map/metro_wall_tile_a / _b       站厅釉面砖（白 / 米白，300×150mm 错缝）
     coord2map/metro_platform_floor         站台防滑水磨石砖（中灰暖调，R603-Q5-M15 提亮）
     coord2map/metro_ceiling_panel          吊顶浅灰铝板（分缝 + 拉丝）
     coord2map/metro_tunnel_liner           隧道管片混凝土（分缝 + 螺栓孔）
  2) 自发光件（UnlitGeneric）：
     coord2map/metro_light_tube             吊顶连续灯槽发光面
     coord2map/metro_sign_station_1..4      站名灯箱（蓝底白字中英）
     coord2map/metro_sign_direction         吊挂导向牌（箭头 + 出口/站台）
     coord2map/metro_map                    线网图（512×512）
     coord2map/metro_poster_a / _b          站厅海报（竖版，替代 shopfront）
     coord2map/metro_line_a / _b            线路色带（蓝 / 橙）
  3) 同步写入仓库 materials/coord2map、游戏目录 loose materials/coord2map，
     并把基础材质登记到 materials/materials_index.json 的 project_owned。

用法：
  python tool/make_r603_metro_materials.py            # 生成 + 部署 + 更新索引
  python tool/make_r603_metro_materials.py --preview  # 额外在 Work 目录留 PNG 预览
"""
import os
import sys
import json
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
from srctools.vtf import VTF, ImageFormats, VTFFlags

REPO_MAT = r"D:\L4D2_Work\repo\materials\coord2map"
GAME_MAT = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map"
INDEX_JSON = r"D:\L4D2_Work\repo\materials\materials_index.json"
PREVIEW_DIR = r"D:\L4D2_Work\_r603_metro_w0\tex_preview"

FONT_CN = r"C:\Windows\Fonts\msyhbd.ttc"      # 微软雅黑粗体：站名/导向中文
FONT_EN = r"C:\Windows\Fonts\arialbd.ttf"     # Arial 粗体：英文占位
FONT_CN_R = r"C:\Windows\Fonts\msyh.ttc"      # 微软雅黑常规：线网图小字

# 所有需要登记到 project_owned 的“基础材质名”（法线贴图不单独登记，随 VMT 引用）
OWNED_BASE = [
    "metro_wall_tile_a", "metro_wall_tile_b", "metro_platform_floor",
    "metro_ceiling_panel", "metro_tunnel_liner", "metro_light_tube",
    "metro_sign_station_1", "metro_sign_station_2", "metro_sign_station_3", "metro_sign_station_4",
    "metro_sign_direction", "metro_line_a", "metro_line_b", "metro_map",
    "metro_poster_a", "metro_poster_b", "metro_entrance_a", "metro_entrance_b",
    "metro_car_body", "metro_car_seat", "metro_car_floor",
]


def write_vtf_bgr(path, img, normal=False):
    """写未压缩 BGR888 VTF 7.4（带完整 mip 链）；法线贴图加 NORMAL 标记。"""
    w, h = img.size
    flags = VTFFlags.NORMAL if normal else VTFFlags(0)
    vtf = VTF(w, h, version=(7, 4), flags=flags, fmt=ImageFormats.BGR888, bump_scale=1.0)
    frame = vtf.get()
    # BGR888 文件字节序是蓝、绿、红 —— 与 hq_r565_to_vtf.py 同口径，避免法线方向错位
    arr = np.asarray(img.convert("RGB"), np.uint8)[:, :, ::-1].copy()
    frame.copy_from(arr.tobytes(), ImageFormats.BGR888)
    vtf.compute_mipmaps()
    with open(path, "wb") as f:
        vtf.save(f)


def write_vmt(path, text):
    """VMT 是纯 ASCII 文本，统一 UTF-8 写出（内容只用英文键值）。"""
    with open(path, "w", encoding="utf-8", newline="\r\n") as f:
        f.write(text.strip() + "\n")


def lightmapped_vmt(name, surfaceprop="concrete", phong=(12, 0.12), bump=None, tint=None, texscale=None):
    """生成 LightmappedGeneric VMT；bump 为不含 coord2map/ 前缀的法线贴图名。
    texscale 用于把 512 贴图缩到 128 世界单位（贴图密度 4x），避免瓷砖在墙面上大得像巨石。"""
    exp, boost = phong
    lines = [
        '"LightmappedGeneric"',
        "{",
        f'\t"$basetexture" "coord2map/{name}"',
        f'\t"$surfaceprop" "{surfaceprop}"',
    ]
    if bump:
        lines.append(f'\t"$bumpmap" "coord2map/{bump}"')
    if texscale is not None:
        lines.append(f'\t"$texturescale" "{texscale}"')
    lines += [
        f'\t"$phong" "1"',
        f'\t"$phongexponent" "{exp}"',
        f'\t"$phongboost" "{boost}"',
        '\t"$phongfresnelranges" "[0.04 0.18 0.45]"',
    ]
    if tint:
        lines.append(f'\t"$color2" "[{tint[0]} {tint[1]} {tint[2]}]"')
    lines.append("}")
    return "\n".join(lines)


def unlit_vmt(name, surfaceprop="metal", flip_v=False):
    """自发光/指示牌 VMT：UnlitGeneric 保证暗站厅里文字可读。
    【R603-Q4】flip_v=True 时加 $basetexturetransform 垂直翻转：VMF 竖直面 V 轴朝世界 +Z，
    文字/线网图直接贴会 180° 倒置；只在带文字/图案的指示牌材质上翻转，不动纯色灯管与瓷砖。"""
    lines = [
        '"UnlitGeneric"',
        "{",
        f'\t"$basetexture" "coord2map/{name}"',
        f'\t"$surfaceprop" "{surfaceprop}"',
        '\t"%keywords" "l4d2,metro,sign"',
    ]
    if flip_v:
        lines.append('\t"$basetexturetransform" "center .5 .5 scale 1 -1 translate 0 0"')
    lines.append("}")
    return "\n".join(lines)


def normal_from_height(height, strength=2.0):
    """把 0..1 高度图转切线空间法线图（RGB，DirectX G 向下）。"""
    h = height.astype(np.float32)
    gy, gx = np.gradient(h)
    nx = -gx * strength
    ny = gy * strength
    nz = np.ones_like(nx)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx, ny, nz = nx / ln, ny / ln, nz / ln
    rgb = np.stack([(nx * 0.5 + 0.5) * 255, (ny * 0.5 + 0.5) * 255, (nz * 0.5 + 0.5) * 255], axis=-1)
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")


def make_tile_texture(size, cols, rows, tile_rgb, grout_rgb, stagger=True, seed=1, gloss=1.0):
    """绘制釉面墙砖：错缝排列 + 逐块微色差 + 倒角高光/阴影，返回 (RGB, 高度图)。"""
    rng = np.random.default_rng(seed)
    img = np.zeros((size, size, 3), np.float32)
    img[:, :] = grout_rgb
    height = np.zeros((size, size), np.float32)
    tw, th = size / cols, size / rows
    gap = max(2, int(round(size / 256 * 2)))     # 砖缝宽约 2px
    for r in range(rows):
        off = (tw / 2) if (stagger and r % 2 == 1) else 0
        for c in range(cols + 1):
            x0 = int(round(c * tw - off))
            x1 = int(round((c + 1) * tw - off))
            y0 = int(round(r * th))
            y1 = int(round((r + 1) * th))
            xa, xb = max(0, x0 + gap), min(size, x1 - gap)
            ya, yb = max(0, y0 + gap), min(size, y1 - gap)
            if xb <= xa or yb <= ya:
                continue
            # 逐块微色差：标量明暗 ±3 级 + 每通道 ±1，避免白砖出现粉/绿彩偏
            j = rng.integers(-3, 4)
            jitter = np.array([j, j, j], np.float32) + rng.integers(-1, 2, size=3).astype(np.float32)
            base = np.array(tile_rgb, np.float32) + jitter
            patch = np.zeros((yb - ya, xb - xa, 3), np.float32)
            patch[:, :] = base
            # 釉面反光：左上到右下柔和渐变 + 顶部高光带
            yy = np.linspace(0, 1, yb - ya)[:, None]
            xx = np.linspace(0, 1, xb - xa)[None, :]
            sheen = (1.0 - yy * 0.08) * gloss - xx * 0.08
            patch *= sheen[:, :, None]
            patch[:max(1, (yb - ya) // 12), :, :] += 10 * gloss
            # 底边与右边压暗，模拟倒角阴影
            bw = max(1, (yb - ya) // 22)
            patch[-bw:, :, :] -= 18 * gloss
            patch[:, -bw:, :] -= 12 * gloss
            img[ya:yb, xa:xb] = patch
            # 高度：砖面高、砖缝低，边缘做 1px 斜坡
            height[ya:yb, xa:xb] = 0.72
            height[ya:min(yb, ya + 2), xa:xb] = 0.55
            height[max(ya, yb - 2):yb, xa:xb] = 0.50
            height[ya:yb, xa:min(xb, xa + 2)] = 0.55
            height[ya:yb, max(xa, xb - 2):xb] = 0.50
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB"), height


def make_terrazzo_texture(size=512, n=4, seed=7):
    """站台防滑水磨石砖：4×4 中灰暖调砖 + 碎石骨料 + 砖缝，返回 (RGB, 高度)。
    【R603-Q5-M15】原底色 (82,78,72) 过暗使“低头看地”6 帧均值仅 60~90；
    提亮到 (128,122,112) 并同步抬高砖缝，保持骨料反差但不再把整组亮度拖到 105 以下。"""
    rng = np.random.default_rng(seed)
    img = np.zeros((size, size, 3), np.float32)
    img[:, :] = (72, 68, 62)
    height = np.zeros((size, size), np.float32)
    step = size // n
    gap = 3
    for r in range(n):
        for c in range(n):
            x0, y0 = c * step + gap, r * step + gap
            x1, y1 = (c + 1) * step - gap, (r + 1) * step - gap
            # 标量明暗 ±5 + 极弱通道差（±1），防止水磨石砖出现明显粉/绿块
            j = rng.integers(-5, 6)
            base = np.array((128, 122, 112), np.float32) + np.array([j, j, j], np.float32) + rng.integers(-1, 2, size=3)
            patch = np.zeros((y1 - y0, x1 - x0, 3), np.float32)
            patch[:, :] = base
            # 细碎骨料颗粒：20×20 网格随机亮点/暗点
            for _ in range(220):
                px = rng.integers(0, x1 - x0)
                py = rng.integers(0, y1 - y0)
                rad = int(rng.integers(0, 3))
                tone = rng.choice([-18, -12, 14, 24])
                patch[max(0, py - rad):min(y1 - y0, py + rad + 1),
                      max(0, px - rad):min(x1 - x0, px + rad + 1), :] += tone
            # 底部/右侧轻微压暗，增强砖块分界
            patch[-2:, :, :] -= 16
            patch[:, -2:, :] -= 10
            img[y0:y1, x0:x1] = patch
            height[y0:y1, x0:x1] = 0.68
            height[y0:y1, x0:min(x1, x0 + 2)] = 0.52
            height[y0:y1, max(x0, x1 - 2):x1] = 0.50
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB"), height


def make_ceiling_texture(size=512, n=4, seed=11):
    """吊顶铝板：4×4 浅灰金属板 + 深色分缝 + 水平拉丝纹，返回 (RGB, 高度)。"""
    rng = np.random.default_rng(seed)
    img = np.zeros((size, size, 3), np.float32)
    # 拉丝底纹：按行白噪声做一维平滑
    lines = rng.normal(0, 1, size=(size, 1)).astype(np.float32)
    lines = np.repeat(lines, size, axis=1)
    base = np.array((198, 202, 207), np.float32)[None, None, :]  # 【R603-Q5-M15】186→198，抬升仰视天花帧的漫反射底色
    img[:, :] = base + lines[:, :, None] * 4.0
    height = np.ones((size, size), np.float32) * 0.72
    step = size // n
    seam = 3
    for r in range(n):
        for c in range(n):
            x0, y0 = c * step, r * step
            # 板缝压暗（深灰槽）
            img[y0:y0 + seam, :, :] -= 70
            img[:, x0:x0 + seam, :] -= 70
            height[y0:y0 + seam, :] = 0.25
            height[:, x0:x0 + seam] = 0.25
            # 每块板左上 1px 高光、右下 1px 阴影
            img[y0 + seam:y0 + seam + 1, x0:x0 + step, :] += 22
            img[y0 + seam:, x0 + seam:x0 + seam + 1, :] += 14
            # 板中心极轻微凹陷，像冲孔铝板/矿棉板
            cx, cy = x0 + step // 2, y0 + step // 2
            yy, xx = np.mgrid[0:size, 0:size]
            d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
            mask = d < step * 0.10
            img[mask] -= 5
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB"), height


def make_tunnel_liner(size=512):
    """隧道管片混凝土：浅灰底 + 大块管片分缝 + 螺栓孔 + 竖向水渍，返回 (RGB, 高度)。"""
    rng = np.random.default_rng(23)
    base = np.zeros((size, size, 3), np.float32)
    base[:, :] = (128, 126, 120)
    # 云状噪点（低频）
    small = rng.normal(0, 1, (32, 32)).astype(np.float32)
    low = np.asarray(Image.fromarray(((small - small.min()) / (float(small.max() - small.min()) + 1e-6) * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC), np.float32) / 255.0
    base += (low[:, :, None] - 0.5) * 26
    img = base.copy()
    height = np.ones((size, size), np.float32) * 0.75
    # 2 列 × 3 行管片分缝
    for x in (0, size // 2):
        img[:, max(0, x - 3):x + 3, :] -= 46
        height[:, max(0, x - 3):x + 3] = 0.25
    for y in range(0, size, size // 3):
        img[max(0, y - 3):y + 3, :, :] -= 40
        height[max(0, y - 3):y + 3, :] = 0.28
    # 螺栓孔：每块管片四角
    d = ImageDraw.Draw(Image.fromarray(np.zeros((1, 1, 3), np.uint8)))
    for r in range(3):
        for c in range(2):
            cx0, cy0 = c * size // 2, r * size // 3
            for dx, dy in ((30, 30), (size // 2 - 30, 30), (30, size // 3 - 30), (size // 2 - 30, size // 3 - 30)):
                cx, cy = cx0 + dx, cy0 + dy
                yy, xx = np.mgrid[0:size, 0:size]
                m = (xx - cx) ** 2 + (yy - cy) ** 2 < 25
                img[m] -= 48
                height[m] = 0.32
    # 竖向水渍条纹
    for _ in range(14):
        x = int(rng.integers(0, size))
        w = int(rng.integers(2, 7))
        img[:, x:x + w, :] -= rng.integers(6, 16)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB"), height


def make_light_tube(w=512, h=128):
    """吊顶灯槽发光面：冷白渐变，两端压灰模拟灯管端盖，外框留金属边。"""
    img = np.zeros((h, w, 3), np.float32)
    yy = np.linspace(0, 1, h)[:, None]
    # 中心最亮，向上下边缘略收
    core = 0.82 + 0.18 * np.exp(-((yy - 0.5) / 0.24) ** 2)
    base = np.array((224, 238, 255), np.float32)[None, None, :] * core[:, :, None]
    img[:, :] = base
    # 端盖：左右各 18px 压成浅灰金属色
    img[:, :18, :] = (150, 158, 168)
    img[:, -18:, :] = (150, 158, 168)
    img[:4, :, :] *= 0.72
    img[-4:, :, :] *= 0.72
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")


def _font(path, size):
    """加载字体，失败则退回默认字体（保证脚本在无该字体机器也能跑）。"""
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def make_text_sign(w, h, lines, bg=(18, 62, 140), fg=(238, 242, 248), border=True):
    """通用平面指示牌：纯色底 + 居中多行文字/箭头（lines 为 (文本, 字体文件, 字号, 垂直偏移)）。"""
    img = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(img)
    if border:
        d.rectangle([5, 5, w - 6, h - 6], outline=(232, 236, 242), width=3)
    for text, fpath, fsize, cy, fill in lines:
        font = _font(fpath, fsize)
        bb = d.textbbox((0, 0), text, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        d.text(((w - tw) / 2 - bb[0], cy - th / 2 - bb[1]), text, font=font, fill=fill)
    return img


def make_direction_sign(w=1024, h=128):
    """蓝底白字吊挂导向牌：左右箭头 + 出口/站台中英文。"""
    img = Image.new("RGB", (w, h), (16, 58, 136))
    d = ImageDraw.Draw(img)
    d.rectangle([4, 4, w - 5, h - 5], outline=(232, 236, 242), width=3)
    # 左右箭头（实心三角 + 柄）
    def arrow(cx, cy, dirn):
        if dirn < 0:
            pts = [(cx - 34, cy), (cx - 6, cy - 24), (cx - 6, cy + 24)]
            d.rectangle([cx - 6, cy - 8, cx + 34, cy + 8], fill=(238, 242, 248))
        else:
            pts = [(cx + 34, cy), (cx + 6, cy - 24), (cx + 6, cy + 24)]
            d.rectangle([cx - 34, cy - 8, cx + 6, cy + 8], fill=(238, 242, 248))
        d.polygon(pts, fill=(238, 242, 248))
    arrow(70, h // 2, -1)
    arrow(w - 70, h // 2, +1)
    f_cn, f_en = _font(FONT_CN, 46), _font(FONT_EN, 24)
    t1 = "出口 EXIT  ·  站台 PLATFORM"
    bb = d.textbbox((0, 0), t1, font=f_cn)
    d.text(((w - (bb[2] - bb[0])) / 2 - bb[0], 18), t1, font=f_cn, fill=(240, 244, 250))
    t2 = "← 人民广场 RENMIN SQUARE      科技园区 TECH PARK →"
    f_cn2 = _font(FONT_CN_R, 24)
    bb2 = d.textbbox((0, 0), t2, font=f_cn2)
    d.text(((w - (bb2[2] - bb2[0])) / 2 - bb2[0], 80), t2, font=f_cn2, fill=(206, 220, 240))
    return img


def make_line_tex(color_a, color_b, w=128, h=128):
    """线路色带：上下渐变 + 中央细白高光条，用于立柱/导向条块。"""
    img = np.zeros((h, w, 3), np.float32)
    yy = np.linspace(0, 1, h)[:, None]
    ca, cb = np.array(color_a, np.float32), np.array(color_b, np.float32)
    img[:, :] = ca[None, None, :] * (1 - yy[:, :, None]) + cb[None, None, :] * yy[:, :, None]
    img[h // 2 - 6:h // 2 + 6, :, :] += 26
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")


def make_route_map(size=512):
    """线网图：米白底 + 蓝/橙两条线路 + 4 个换乘/普通站圆点 + 中英文站名。"""
    img = Image.new("RGB", (size, size), (240, 241, 237))
    d = ImageDraw.Draw(img)
    d.rectangle([6, 6, size - 7, size - 7], outline=(28, 36, 52), width=3)
    f_title = _font(FONT_CN, 34)
    d.text((26, 18), "线网图  ROUTE MAP", font=f_title, fill=(20, 38, 72))
    d.line([(26, 68), (size - 26, 68)], fill=(28, 36, 52), width=2)
    # 蓝色线路：左上到右下折线
    blue = [(64, 130), (190, 130), (300, 240), (300, 430)]
    d.line(blue, fill=(24, 78, 168), width=16, joint="curve")
    # 橙色线路：左下到右上再横穿
    orange = [(70, 430), (240, 260), (430, 260)]
    d.line(orange, fill=(224, 116, 26), width=14, joint="curve")
    stations = [(64, 130, "人民广场", -54), (190, 130, "滨江大道", -16), (300, 240, "科技园区", -16), (300, 430, "火车站", -16)]
    f_s = _font(FONT_CN_R, 22)
    for i, (x, y, name, dy) in enumerate(stations):
        # 普通站白芯彩环，换乘站更粗
        rad = 15 if i in (1, 2) else 12
        d.ellipse([x - rad, y - rad, x + rad, y + rad], fill=(248, 248, 244), outline=(20, 38, 72), width=5)
        # 站名放线路旁，人民广场单独上移避开蓝线
        if i == 0:
            d.text((x - 20, y + dy), name, font=f_s, fill=(20, 28, 44))
        else:
            d.text((x + 22, y + dy), name, font=f_s, fill=(20, 28, 44))
    # 换乘标识
    d.text((332, 214), "换乘 TRANSFER", font=_font(FONT_EN, 18), fill=(120, 60, 20))
    d.text((26, 470), "1号线 LINE 1   ·   2号线 LINE 2", font=_font(FONT_CN_R, 20), fill=(50, 58, 72))
    return img


def make_poster(kind):
    """站厅竖版海报（256×512）：a=安全乘车蓝白，b=文明出行橙白。"""
    w, h = 256, 512
    if kind == "a":
        bg, accent, fg = (24, 70, 148), (228, 236, 248), (238, 242, 248)
    else:
        bg, accent, fg = (208, 106, 26), (250, 240, 224), (46, 24, 8)
    img = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(img)
    d.rectangle([10, 10, w - 11, h - 11], outline=accent, width=4)
    f_title = _font(FONT_CN, 42)
    f_sub = _font(FONT_EN, 22)
    f_body = _font(FONT_CN_R, 24)
    title = "安全乘车" if kind == "a" else "文明出行"
    sub = "SAFE RIDE" if kind == "a" else "CIVILIZED RIDE"
    bb = d.textbbox((0, 0), title, font=f_title)
    d.text(((w - (bb[2] - bb[0])) / 2 - bb[0], 42), title, font=f_title, fill=fg)
    bb = d.textbbox((0, 0), sub, font=f_sub)
    d.text(((w - (bb[2] - bb[0])) / 2 - bb[0], 104), sub, font=f_sub, fill=accent)
    # 简笔列车图形：车体圆角矩形 + 车窗 + 轨道
    x0, y0, x1, y1 = 38, 165, 218, 330
    d.rounded_rectangle([x0, y0, x1, y1], radius=22, fill=(232, 238, 244), outline=(20, 28, 42), width=5)
    for k in range(3):
        xx = x0 + 16 + k * 52
        d.rounded_rectangle([xx, y0 + 28, xx + 38, y0 + 86], radius=8, fill=(28, 54, 96), outline=(20, 28, 42), width=3)
    d.rectangle([x0 + 10, y0 + 104, x1 - 10, y0 + 112], fill=accent)
    d.line([(x0 - 12, y1 + 22), (x1 + 12, y1 + 22)], fill=fg, width=5)
    for sxx in (x0 + 30, x1 - 30):
        d.ellipse([sxx - 13, y1 - 5, sxx + 13, y1 + 21], fill=(20, 28, 42), outline=fg, width=3)
    # 两行说明文案（占位，不依赖外部字体）
    lines = (["排队候车", "先下后上"] if kind == "a" else ["礼让有序", "保持畅通"])
    for i, t in enumerate(lines):
        bb = d.textbbox((0, 0), t, font=f_body)
        d.text(((w - (bb[2] - bb[0])) / 2 - bb[0], 380 + i * 42), t, font=f_body, fill=fg)
    return img



def make_car_body(size=512):
    """地铁车厢不锈钢外壳：浅银灰拉丝底 + 竖向分板缝 + 铆钉 + 轻微氧化污渍。"""
    rng = np.random.default_rng(41)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    base = np.full((size, size, 3), (166.0, 172.0, 176.0), np.float32)
    # 竖向细拉丝：逐列微亮度差 + 高频噪声
    col = (rng.normal(0, 5.0, size)).astype(np.float32)
    base += col[None, :, None] * np.array([1.0, 1.0, 1.0], np.float32)
    noise = rng.normal(0, 3.0, (size, size)).astype(np.float32)
    base += noise[:, :, None]
    # 8 块竖向蒙皮板：板缝 2px 深槽，板间微差
    pw = size // 8
    for k in range(8):
        x0 = k * pw
        shade = 1.0 + (0.035 if k % 2 == 0 else -0.02)
        base[:, x0:x0 + pw, :] *= shade
        base[:, x0:x0 + 2, :] *= 0.58
        base[:, x0 + 2:x0 + 4, :] *= 1.07
        # 每块板上下两排铆钉
        for cy in (int(size * 0.22), int(size * 0.78)):
            for cx in (x0 + 9, x0 + pw - 9):
                base[cy - 2:cy + 2, cx - 2:cx + 2, :] *= 0.72
                base[cy - 3:cy - 2, cx - 3:cx + 3, :] *= 1.12
    # 上半部更亮的不锈钢高光带，下半部略压暗（用于外墙裙带上方的金属带）
    grad = np.linspace(1.08, 0.9, size, dtype=np.float32)
    base *= grad[:, None, None]
    # 零散水渍/锈点
    for _ in range(90):
        cx = int(rng.integers(0, size)); cy = int(rng.integers(0, size))
        r = int(rng.integers(1, 4))
        base[max(0, cy - r):cy + r, max(0, cx - r // 2):cx + r // 2, :] *= 0.82
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB")


def make_car_seat(size=256):
    """车厢座椅：蓝色人造革，竖向压条 + 细纹。
    【R603-Q5-M15】提亮蓝椅底色（R48/74/128 起），避免车厢内 4 向被深蓝座椅压黑。"""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    rib = 0.5 + 0.5 * np.cos(xx / size * 2.0 * np.pi * 12.0)
    base = np.zeros((size, size, 3), np.float32)
    base[:, :, 0] = 48 + 22 * rib
    base[:, :, 1] = 74 + 30 * rib
    base[:, :, 2] = 128 + 40 * rib
    rng = np.random.default_rng(43)
    base += rng.normal(0, 2.5, (size, size, 1)).astype(np.float32)
    # 细缝线
    for gy in (int(size * 0.2), int(size * 0.8)):
        base[gy:gy + 2, :, :] *= 0.55
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB")


def make_car_floor(size=512):
    """车厢防滑地板：炭灰橡胶底 + 菱形防滑凸点 + 磨痕。
    【R603-Q5-M15】底色 46→74，抬升 Q4 车内俯视/平视帧整体亮度。"""
    rng = np.random.default_rng(47)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    base = np.full((size, size, 3), (74.0, 76.0, 80.0), np.float32)
    # 6x6 块地板砖缝
    step = size // 6
    for k in range(0, size, step):
        base[k:k + 3, :, :] *= 0.62
        base[:, k:k + 3, :] *= 0.62
    # 菱形凸点阵列，点中心提亮、边缘略暗
    for gy in range(step // 4, size, step // 2):
        for gx in range(step // 4, size, step // 2):
            d2 = ((xx - gx) ** 2 + (yy - gy) ** 2)
            mask = d2 < 26
            base[mask] += 26.0
    base += rng.normal(0, 4.0, (size, size, 1)).astype(np.float32)
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB")

def deployed(name, ext, data=None):
    """同步写入仓库与游戏目录；data 为空表示从仓库复制。"""
    for dst in (REPO_MAT, GAME_MAT):
        os.makedirs(dst, exist_ok=True)
        p = os.path.join(dst, f"{name}.{ext}")
        if data is None:
            src = os.path.join(REPO_MAT, f"{name}.{ext}")
            if os.path.abspath(src) == os.path.abspath(p):
                continue
            with open(src, "rb") as f:
                data2 = f.read()
        else:
            data2 = data
        with open(p, "wb") as f:
            f.write(data2)


def deploy_image(name, img, normal=False, flip_v=False):
    """把 PIL 图像写成仓库 VTF 并镜像到游戏目录。
    【R603-Q4 修正】flip_v=True：把带文字的指示牌源位图先上下翻转再编码 VTF。
    实拍验证 VMF 竖直面的贴图呈上下镜像，UnlitGeneric 的 $basetexturetransform 在本机未生效，
    因此改为直接在源像素上翻转（文字牌 8 张），保持运行期零依赖。"""
    if flip_v:
        img = ImageOps.flip(img)
    p_repo = os.path.join(REPO_MAT, f"{name}.vtf")
    os.makedirs(REPO_MAT, exist_ok=True)
    write_vtf_bgr(p_repo, img, normal=normal)
    with open(p_repo, "rb") as f:
        deployed(name, "vtf", f.read())
    if PREVIEW_ON:
        os.makedirs(PREVIEW_DIR, exist_ok=True)
        img.save(os.path.join(PREVIEW_DIR, f"{name}.png"))


def deploy_vmt(name, text):
    """把 VMT 文本写入仓库并镜像到游戏目录。"""
    p_repo = os.path.join(REPO_MAT, f"{name}.vmt")
    with open(p_repo, "w", encoding="utf-8", newline="\r\n") as f:
        f.write(text.strip() + "\n")
    with open(p_repo, "rb") as f:
        deployed(name, "vmt", f.read())


def update_index():
    """把 W1 基础材质登记到 materials_index.json.project_owned 并校验落盘。"""
    d = json.load(open(INDEX_JSON, encoding="utf-8-sig"))
    po = d["project_owned"]
    names = list(po.get("names", []))
    entries = po.get("entries", [])
    have = {e["name"] for e in entries}
    for base in OWNED_BASE:
        full = f"coord2map/{base}"
        if full not in names:
            names.append(full)
        if full not in have:
            vmt = os.path.join(REPO_MAT, f"{base}.vmt")
            vtf = os.path.join(REPO_MAT, f"{base}.vtf")
            if not (os.path.exists(vmt) and os.path.exists(vtf)):
                raise RuntimeError(f"材质未落盘：{full}")
            entries.append({
                "name": full,
                "vmt": f"materials/coord2map/{base}.vmt",
                "vtf": f"materials/coord2map/{base}.vtf",
                "basetexture": full,
                "verified": True,
            })
    po["names"] = names
    po["entries"] = entries
    po["count"] = len(names)
    # coord2map.names 保持与 project_owned 同步，便于人工审计
    cn = d["coord2map"].setdefault("names", [])
    for base in OWNED_BASE:
        nm = f"coord2map/{base}"
        if nm not in cn:
            cn.append(nm)
    d["coord2map"]["count"] = len(cn)
    json.dump(d, open(INDEX_JSON, "w", encoding="utf-8"), ensure_ascii=False, indent=2)


def main():
    global PREVIEW_ON
    PREVIEW_ON = "--preview" in sys.argv
    os.makedirs(REPO_MAT, exist_ok=True)
    os.makedirs(GAME_MAT, exist_ok=True)

    # 1) 站厅瓷砖 A/B（4 列 × 8 行错缝 + $texturescale 0.25 → 单砖 32×16u≈0.8×0.4m）
    # 【R603-Q5 二轮视觉】原白釉面 (226,226,220) 在顶灯直射下局部成片死白；压到 (214,215,210) 并把 phong 36/0.22→28/0.16，
    #   保留白瓷砖的洁净感，同时收掉局部高光溢出（M15 三图曝光仍有足够余量，配色不变）。
    for name, tile_rgb, seed in (
        ("metro_wall_tile_a", (214, 215, 210), 3),   # 白釉面（压亮防高光溢出）
        ("metro_wall_tile_b", (206, 216, 223), 5),   # 米白偏冷（同步压亮）
    ):
        img, hgt = make_tile_texture(512, 4, 8, tile_rgb, (96, 100, 102), stagger=True, seed=seed)
        deploy_image(name, img)
        deploy_image(name + "_n", normal_from_height(hgt, strength=3.2), normal=True)
        deploy_vmt(name, lightmapped_vmt(name, "tile", phong=(28, 0.16), bump=name + "_n", texscale=0.25))

    # 2) 站台防滑水磨石砖（6×6 + scale 0.25 → 单砖约 0.53m）
    img, hgt = make_terrazzo_texture(512, 6, 7)
    deploy_image("metro_platform_floor", img)
    deploy_image("metro_platform_floor_n", normal_from_height(hgt, strength=2.2), normal=True)
    deploy_vmt("metro_platform_floor", lightmapped_vmt("metro_platform_floor", "concrete", phong=(18, 0.10), bump="metro_platform_floor_n", texscale=0.25))

    # 3) 吊顶浅灰铝板（4×4 + scale 0.25 → 单板约 0.8m）
    img, hgt = make_ceiling_texture(512, 4)
    deploy_image("metro_ceiling_panel", img)
    deploy_image("metro_ceiling_panel_n", normal_from_height(hgt, strength=1.8), normal=True)
    deploy_vmt("metro_ceiling_panel", lightmapped_vmt("metro_ceiling_panel", "metal", phong=(24, 0.16), bump="metro_ceiling_panel_n", texscale=0.25))

    # 4) 隧道管片（W2 M18 使用，先生成入库）
    img, hgt = make_tunnel_liner(512)
    deploy_image("metro_tunnel_liner", img)
    deploy_image("metro_tunnel_liner_n", normal_from_height(hgt, strength=2.5), normal=True)
    deploy_vmt("metro_tunnel_liner", lightmapped_vmt("metro_tunnel_liner", "concrete", phong=(10, 0.06), bump="metro_tunnel_liner_n"))

    # 5) 灯槽发光面（UnlitGeneric）
    deploy_image("metro_light_tube", make_light_tube(512, 128))
    deploy_vmt("metro_light_tube", unlit_vmt("metro_light_tube", "metal"))

    # 6) 四站站名灯箱（1024×128）
    stations = [
        ("人民广场", "RENMIN SQUARE"),
        ("滨江大道", "BINJIANG AVENUE"),
        ("科技园区", "TECH PARK"),
        ("火车站", "RAILWAY STATION"),
    ]
    for i, (cn, en) in enumerate(stations, 1):
        img = make_text_sign(1024, 128, [
            (cn, FONT_CN, 58, 46, (240, 244, 250)),
            (en, FONT_EN, 26, 101, (196, 214, 240)),
        ])
        deploy_image(f"metro_sign_station_{i}", img, flip_v=True)
        deploy_vmt(f"metro_sign_station_{i}", unlit_vmt(f"metro_sign_station_{i}", "metal"))

    # 7) 导向牌（1024×128）
    deploy_image("metro_sign_direction", make_direction_sign(1024, 128), flip_v=True)
    deploy_vmt("metro_sign_direction", unlit_vmt("metro_sign_direction", "metal"))
    # 7b) 竖井雨棚出入口编号牌 A / B（512×128，蓝底白字）
    for tag, label in (("a", "A 入口  ENTRANCE A"), ("b", "B 入口  ENTRANCE B")):
        img = make_text_sign(512, 128, [(label, FONT_CN, 40, 64, (240, 244, 250))], bg=(18, 62, 140))
        deploy_image(f"metro_entrance_{tag}", img)
        deploy_vmt(f"metro_entrance_{tag}", unlit_vmt(f"metro_entrance_{tag}", "metal"))

    # 8) 线网图 / 海报 / 线路色带
    deploy_image("metro_map", make_route_map(512), flip_v=True)
    deploy_vmt("metro_map", unlit_vmt("metro_map", "metal"))
    for k in ("a", "b"):
        deploy_image(f"metro_poster_{k}", make_poster(k), flip_v=True)
        deploy_vmt(f"metro_poster_{k}", unlit_vmt(f"metro_poster_{k}", "metal"))
    deploy_image("metro_line_a", make_line_tex((28, 86, 178), (14, 54, 128)))
    deploy_vmt("metro_line_a", lightmapped_vmt("metro_line_a", "metal", phong=(20, 0.12)))
    deploy_image("metro_line_b", make_line_tex((236, 132, 38), (196, 86, 18)))
    deploy_vmt("metro_line_b", lightmapped_vmt("metro_line_b", "metal", phong=(20, 0.12)))

    # 9) 废车厢专用材质：不锈钢外壳 / 深蓝座椅 / 防滑地板
    deploy_image("metro_car_body", make_car_body(512))
    deploy_vmt("metro_car_body", lightmapped_vmt("metro_car_body", "metal", phong=(36, 0.30), texscale=0.25))
    deploy_image("metro_car_seat", make_car_seat(256))
    deploy_vmt("metro_car_seat", lightmapped_vmt("metro_car_seat", "plastic", phong=(28, 0.22), texscale=0.5))
    deploy_image("metro_car_floor", make_car_floor(512))
    deploy_vmt("metro_car_floor", lightmapped_vmt("metro_car_floor", "metal", phong=(32, 0.26), texscale=0.25))

    update_index()
    print(f"[R603] W1 地铁材质生成完成：{len(OWNED_BASE)} 个基础材质 + 法线，已写入仓库与游戏目录")


if __name__ == "__main__":
    main()