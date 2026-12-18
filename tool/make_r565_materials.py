# -*- coding: utf-8 -*-
# R565 材质写实化生成脚本（city 墙面/外壁/窗户专项）· 外观量化门禁版
# 通路沿用 R82 已验证先例：Pillow+numpy 出 albedo/法线 → srctools 写 VTF 7.4
#   - 不透明 albedo：DXT1；透明材质（curtain）：DXT5 保留 alpha
#   - 法线：DXT5 + NORMAL/HINT_DXT5 标志；mipmap 链 compute_mipmaps
# 素材来源：仓库 assets/r82_cc0（ambientCG CC0 1.0）；窗户/幕墙/封板为程序化绘制。
# 输出：仓库 materials/coord2map/，并同步镜像到游戏 left4dead2/materials/coord2map/。
# 外观判据（P50 中位明度 / P5–P95 跨度）见 tool/r565_appearance_stats.py，生成后必须复算过检。
from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
from srctools.vtf import VTF, VTFFlags, ImageFormats

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
CC0 = REPO / "assets" / "r82_cc0"
REPO_MAT = REPO / "materials" / "coord2map"
GAME_MAT = GAME / "materials" / "coord2map"
WORK = Path(r"D:\L4D2_Work\_r565_mat")
PREVIEW = WORK / "previews"
BACKUP = WORK / "backup_old"

SIZE = 1024
rng = np.random.default_rng(20261218)

# ---- 材质配方：名称 -> 配置 ----
# photo: (CC0 集名, 目标中间调 RGB, 饱和, 亮度, 对比度)；None=全程序化
# normal: photo / height / none；normal_strength 法线强度
# phong:  (exponent, boost, tint)；None=哑光
RECIPES = {
    "brick": {
        "shader": "LightmappedGeneric", "surfaceprop": "brick",
        "photo": ("Bricks060", (110, 74, 60), 0.55, 1.05, 1.10),
        "src_share": 0.40, "levels": (70, 200), "contrast_mid": 0.22,
        "normal_src": "photo", "normal_asset": "Bricks060", "normal_strength": 1.05,
        "phong": None, "grime": 0.08, "rust": 0, "procedural": "brick",
    },
    "facade_concrete": {
        "shader": "LightmappedGeneric", "surfaceprop": "concrete",
        "photo": ("Concrete034", (146, 148, 150), 0.10, 1.05, 1.10),
        "src_share": 0.30, "levels": (120, 180), "contrast_mid": 0.42,
        "normal_src": "photo", "normal_asset": "Concrete034", "normal_strength": 0.85,
        "phong": None, "grime": 0.10, "rust": 0, "procedural": "concrete",
    },
    "roof": {
        "shader": "LightmappedGeneric", "surfaceprop": "metal",
        "photo": ("CorrugatedSteel009", (56, 58, 60), 0.12, 0.95, 1.10),
        "src_share": 0.18, "levels": (38, 100), "contrast_mid": 0.26,
        "normal_src": "photo", "normal_asset": "CorrugatedSteel009", "normal_strength": 1.0,
        "phong": None, "grime": 0.08, "rust": 5, "procedural": "roof",
    },
    "shopfront": {
        "shader": "LightmappedGeneric", "surfaceprop": "metal",
        "photo": ("Metal032", (66, 70, 74), 0.14, 0.95, 1.10),
        "src_share": 0.10, "levels": (35, 95),
        "normal_src": "photo", "normal_asset": "Metal032", "normal_strength": 0.70,
        "phong": (14.0, 0.18, (0.46, 0.48, 0.50)), "grime": 0.08, "rust": 3,
        "procedural": "metal_panel",
    },
    "window_glass": {
        "shader": "LightmappedGeneric", "surfaceprop": "glass",
        "photo": None, "normal_src": "height", "normal_strength": 0.12,
        "phong": (160.0, 0.28, (0.40, 0.48, 0.58)), "procedural": "glass",
    },
    "window_lit_warm": {
        "shader": "UnlitGeneric", "surfaceprop": "glass",
        "photo": None, "normal_src": "none", "normal_strength": 0.0,
        "phong": None, "procedural": "lit_warm",
    },
    "window_lit_cool": {
        "shader": "UnlitGeneric", "surfaceprop": "glass",
        "photo": None, "normal_src": "none", "normal_strength": 0.0,
        "phong": None, "procedural": "lit_cool",
    },
    "window_boarded": {
        "shader": "LightmappedGeneric", "surfaceprop": "wood",
        "photo": None, "normal_src": "height", "normal_strength": 0.50,
        "phong": None, "procedural": "boarded",
    },
    "curtain_glass": {
        "shader": "LightmappedGeneric", "surfaceprop": "glass",
        "photo": None, "normal_src": "height", "normal_strength": 0.18,
        "phong": (120.0, 0.25, (0.42, 0.50, 0.58)), "procedural": "curtain",
        "alpha": True, "translucent": True, "nocull": True,
    },
}


# ------------------------- 噪声与微观颗粒 -------------------------

def _noise(size: int, seed: int, blur: float) -> np.ndarray:
    """单尺度噪声 → 高斯模糊，返回 [-1,1] 浮点场。"""
    local = np.random.default_rng(seed)
    n = local.normal(0, 1, (size, size)).astype(np.float32)
    if blur > 0:
        n = np.asarray(Image.fromarray(((n - n.min()) /
            (n.max() - n.min() + 1e-6) * 255).astype(np.uint8)).filter(
            ImageFilter.GaussianBlur(blur)), dtype=np.float32) / 255.0
        n = n * 2 - 1
    return n


def add_grain(img: Image.Image, amp: float = 10.0, seed: int = 0) -> Image.Image:
    """两个八度微观颗粒：细噪（近景砂粒）+ 粗块（色差斑块），不压暗整体。"""
    arr = np.asarray(img, dtype=np.float32)
    fine = _noise(SIZE, seed, 1.0)
    coarse = _noise(SIZE, seed + 101, 22.0)
    grain = amp * (0.6 * fine + 0.4 * coarse)
    arr += grain[:, :, None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def contrast_mid(img: Image.Image, strength: float = 0.25) -> Image.Image:
    """以中位明度为支点拉对比：中位不动，两端向外扩，直接拉开 P5–P95 跨度。"""
    arr = np.asarray(img, dtype=np.float32)
    mid = float(np.median(arr))
    arr = mid + (arr - mid) * (1.0 + strength)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


# ------------------------- 照片读取与调色 -------------------------

def _levels(arr: np.ndarray, lo: float, hi: float) -> np.ndarray:
    """线性色阶拉伸：lo→0，hi→255，中间线性映射，拉开明暗跨度。"""
    return np.clip((arr - lo) / (hi - lo), 0.0, 1.0) * 255.0


def photo_color(asset: str, target, sat=1.0, bright=1.0, contrast=1.0,
                src_share=0.55, levels=(0, 255)) -> Image.Image:
    """读 CC0 Color，压到目标中间调；保留骨料/划痕与色差（源图占比抬高以拉开跨度）。"""
    p = CC0 / asset / f"{asset}_1K-JPG_Color.jpg"
    im = Image.open(p).convert("RGB").resize((SIZE, SIZE), Image.Resampling.LANCZOS)
    ao = CC0 / asset / f"{asset}_1K-JPG_AmbientOcclusion.jpg"
    if ao.exists():
        a = Image.open(ao).convert("L").resize((SIZE, SIZE), Image.Resampling.LANCZOS)
        # AO 只轻微压暗缝口，不再整体罩黑
        a = a.point(lambda v: 255 - int((255 - v) * 0.35))
        im = Image.composite(im, Image.new("RGB", (SIZE, SIZE), (90, 90, 90)), a)
    im = ImageEnhance.Color(im).enhance(sat)
    im = ImageEnhance.Contrast(im).enhance(contrast)
    im = ImageEnhance.Brightness(im).enhance(bright)
    arr = np.array(im, dtype=np.float32)
    # 先做色阶拉伸，再回贴目标中间调
    arr = _levels(arr, levels[0], levels[1])
    lum = arr.mean(axis=2, keepdims=True)
    factor = 0.45 + 0.55 * (lum / 255.0)
    tint = np.array(target, dtype=np.float32)[None, None, :] * factor
    out = tint * (1.0 - src_share) + arr * src_share
    im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")
    return add_grain(im, amp=12.0, seed=hash(asset) % 1000)


def photo_normal(asset: str, strength: float) -> Image.Image:
    p = CC0 / asset / f"{asset}_1K-JPG_NormalGL.jpg"
    im = Image.open(p).convert("RGB").resize((SIZE, SIZE), Image.Resampling.LANCZOS)
    arr = np.array(im, dtype=np.float32)
    arr = 128.0 + (arr - 128.0) * strength
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def height_normal(img: Image.Image, strength: float) -> Image.Image:
    gray = img.convert("L").filter(ImageFilter.GaussianBlur(0.7))
    h = np.array(gray, dtype=np.float32)
    low = np.array(gray.filter(ImageFilter.GaussianBlur(24)), dtype=np.float32)
    h = h - low * 0.35
    gy, gx = np.gradient(h)
    nx = -gx * strength
    ny = gy * strength
    nz = np.full_like(nx, 255.0)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx, ny, nz = nx / ln, ny / ln, nz / ln
    normal = (np.stack([nx, ny, nz], axis=2) * 0.5 + 0.5) * 255.0
    return Image.fromarray(np.clip(normal, 0, 255).astype(np.uint8), "RGB")


def add_grime(img: Image.Image, amount=0.10, streaks=12, seed=0) -> Image.Image:
    """低频污斑 + 自上而下方向雨痕；轻量，避免花脸。"""
    local = np.random.default_rng(20261218 + seed)
    arr = np.array(img, dtype=np.float32)
    raw = _noise(SIZE, 20261218 + seed, 24.0)
    arr *= (1.0 - amount * raw)[:, :, None]
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer, "RGBA")
    for _ in range(streaks):
        x = int(local.integers(0, SIZE)); w = int(local.integers(3, 10))
        y0 = int(local.integers(0, SIZE // 3)); h = int(local.integers(120, SIZE - y0))
        # 自上而下渐隐：底部透明度降低
        draw.rectangle([x, y0, x + w, y0 + h], fill=(30, 32, 32, int(local.integers(6, 16))))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def add_rust(img: Image.Image, count=5) -> Image.Image:
    local = np.random.default_rng(31 + count)
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer, "RGBA")
    for _ in range(count):
        x = int(local.integers(0, SIZE)); y = int(local.integers(0, SIZE))
        r = int(local.integers(8, 30))
        draw.ellipse([x, y, x + r, y + int(r * 0.55)], fill=(104, 58, 30, int(local.integers(12, 24))))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


# ------------------------- 程序化面层 -------------------------

def overlay_brick(img: Image.Image) -> Image.Image:
    """错缝砖墙：浅灰浆缝(~150) + 每砖独立色差 ΔL≥8 + 缺角掉皮 + 1px 凹陷暗边。"""
    local = np.random.default_rng(55)
    mortar = np.array([150, 146, 140], dtype=np.float32)
    out = np.tile(mortar, (SIZE, SIZE, 1))
    src = np.asarray(img, dtype=np.float32)
    row_h, brick_w, gap = 64, 128, 14
    rows = SIZE // row_h
    for r in range(rows):
        off = brick_w // 2 if r % 2 else 0
        for x in range(-off, SIZE, brick_w):
            x0, x1 = x + gap // 2, x + brick_w - gap // 2
            y0, y1 = r * row_h + gap // 2, (r + 1) * row_h - gap // 2
            if x1 <= 0 or x0 >= SIZE:
                continue
            shade = local.uniform(-22, 22)
            tint = np.array([96, 66, 54], dtype=np.float32) + shade
            cx0, cx1 = max(0, x0), min(SIZE, x1)
            cy0, cy1 = max(0, y0), min(SIZE, y1)
            crop = src[cy0:cy1, cx0:cx1]
            h, w = crop.shape[:2]
            tint3 = np.broadcast_to(tint, (h, w, 3))
            brick = crop * 0.45 + tint3 * 0.55
            out[cy0:cy1, cx0:cx1] = brick
            # 底部/右侧 2px 暗边 → 砖缝凹陷感
            out[y1 - 2:y1, x0:x1] *= 0.62
            out[y0:y1, x1 - 2:x1] *= 0.62
            # 随机缺角/掉皮（细碎暗斑，不做整块黑孔）
            if local.random() < 0.18:
                cx = int(local.integers(x0 + 6, max(x0 + 7, x1 - 10)))
                cy = int(local.integers(y0 + 6, max(y0 + 7, y1 - 10)))
                rc = int(local.integers(4, 10))
                out[cy:cy + rc, cx:cx + rc] *= 0.72
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")


def overlay_roof(img: Image.Image) -> Image.Image:
    """波纹钢板：平滑正弦瓦楞棱线（棱线高光/凹槽压暗），配合锈斑拉开明暗跨度。"""
    arr = np.asarray(img.convert("RGB"), dtype=np.float32)
    bh = SIZE // 16
    phase = (np.arange(SIZE) % bh) / bh
    wave = np.cos(2 * np.pi * phase)          # 棱线 1，凹槽 -1
    factor = 1.0 + wave * 0.18
    arr *= factor[:, None, None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def overlay_concrete(img: Image.Image) -> Image.Image:
    """混凝土板：板缝分格 + 凹陷对拉孔 + 竖向雨痕 + 板间色差；孔内暗、下缘亮。"""
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    cols, rows = 2, 4
    cw, ch = SIZE // cols, SIZE // rows
    # 板缝：暗线 + 缝下 1px 高光（凹陷感）
    for c in range(1, cols):
        x = c * cw
        d.rectangle([x - 2, 0, x + 2, SIZE], fill=(58, 60, 62, 220))
        d.rectangle([x + 3, 0, x + 4, SIZE], fill=(190, 192, 194, 80))
    for r in range(1, rows):
        y = r * ch
        d.rectangle([0, y - 2, SIZE, y + 2], fill=(58, 60, 62, 220))
        d.rectangle([0, y + 3, SIZE, y + 4], fill=(190, 192, 194, 80))
    # 每板独立色差（ΔL≥6）+ 凹陷螺栓孔
    local = np.random.default_rng(42)
    for r in range(rows):
        for c in range(cols):
            shade = int(local.integers(-32, 32))
            x0, y0 = c * cw, r * ch
            d.rectangle([x0, y0, x0 + cw, y0 + ch],
                        fill=(118 + shade, 120 + shade, 122 + shade, 80))
            for fx in (0.30, 0.70):
                for fy in (0.30, 0.70):
                    x = x0 + int(cw * fx); y = y0 + int(ch * fy)
                    # 孔内暗 + 下缘亮缘（凹陷，不是贴上去的黑点）
                    d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(44, 46, 48, 220))
                    d.ellipse([x - 5, y + 1, x + 5, y + 5], fill=(178, 180, 182, 100))
    out = Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")
    # 竖向雨痕：宽 20–60px、不透明度 10–24%、板顶往下渐隐
    arr = np.asarray(out, dtype=np.float32)
    local = np.random.default_rng(7)
    for _ in range(8):
        x = int(local.integers(0, SIZE)); w = int(local.integers(30, 70))
        y0 = int(local.integers(0, SIZE // 4)); h = int(local.integers(SIZE // 3, SIZE - y0))
        alpha = local.uniform(0.08, 0.12)
        band = np.linspace(1.0, 0.0, h)[:, None, None]
        arr[y0:y0+h, x:x+w] *= (1.0 - alpha * band)
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    # 底部返潮
    arr = np.asarray(out, dtype=np.float32)
    band = np.linspace(0, 1, SIZE)[:, None, None] ** 2
    arr *= (1.0 - 0.18 * band)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def overlay_metal_panel(img: Image.Image) -> Image.Image:
    """金属门面：四块板直接着色（板间色差拉开跨度）+ 竖缝凹槽 + 拉丝细条纹 + 底部污渍。"""
    arr = np.asarray(img.convert("RGB"), dtype=np.float32)
    local = np.random.default_rng(21)
    pw = SIZE // 4
    for c in range(4):
        shade = local.uniform(-22, 22)
        base = np.array([68, 72, 76], dtype=np.float32) + shade
        slab = arr[:, c * pw:(c + 1) * pw]
        arr[:, c * pw:(c + 1) * pw] = base * 0.85 + slab * 0.15
    # 竖缝凹槽（暗缝 + 缝下高光）
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    for c in range(1, 4):
        x = c * SIZE // 4
        d.rectangle([x - 3, 0, x + 3, SIZE], fill=(24, 26, 28, 235))
        d.rectangle([x + 4, 0, x + 5, SIZE], fill=(150, 152, 154, 80))
    # 拉丝细竖纹（拉开跨度）
    streak = _noise(SIZE, 12, 0.6)
    arr += (streak[:, :, None] * 34)
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    img = Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")
    arr = np.asarray(img, dtype=np.float32)
    band = np.linspace(0, 1, SIZE)[:, None, None] ** 2
    arr *= (1.0 - 0.15 * band)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def _frame(d: ImageDraw.ImageDraw, frame_color=(150, 152, 154), mullion=12, border=20) -> None:
    """窗框：浅灰铝框 + 竖梃/横梁；框内 2px 内凹阴影。"""
    d.rectangle([0, 0, SIZE, SIZE], outline=frame_color, width=border)
    for fx in (1 / 3, 2 / 3):
        x = int(SIZE * fx)
        d.rectangle([x - mullion // 2, border, x + mullion // 2, SIZE - border], fill=frame_color)
    d.rectangle([border, int(SIZE * 0.55), SIZE - border, int(SIZE * 0.55) + mullion], fill=frame_color)


def _glass_grid(img: Image.Image, seed: int, light: tuple, dark: tuple,
                alpha_base: int | None = None) -> Image.Image:
    """6 格玻璃：每格独立色差 ΔL；顶亮底暗竖向渐变；角部水痕，无漂浮方块。"""
    arr = np.asarray(img.convert("RGBA"), dtype=np.float32)
    cw, ch = SIZE // 3, SIZE // 2
    local = np.random.default_rng(seed)
    for r in range(2):
        for c in range(3):
            x0, y0 = c * cw, r * ch
            shade = local.uniform(-6, 6)
            g_r = np.linspace(light[0], dark[0], ch)[:, None]
            g_g = np.linspace(light[1], dark[1], ch)[:, None]
            g_b = np.linspace(light[2], dark[2], ch)[:, None]
            block = np.stack([np.tile(g_r, (1, cw)),
                              np.tile(g_g, (1, cw)),
                              np.tile(g_b, (1, cw))], axis=2)
            block += shade
            arr[y0:y0+ch, x0:x0+cw, :3] = block
            if alpha_base is not None:
                arr[y0:y0+ch, x0:x0+cw, 3] = alpha_base
    # 角部水痕/污渍（贴窗框的条纹，不做漂浮块）
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    for _ in range(5):
        x = int(local.integers(40, SIZE - 120)); y = int(local.integers(40, SIZE - 120))
        w = int(local.integers(20, 50)); h = int(local.integers(30, 90))
        d.rectangle([x, y, x + w, y + h], fill=(28, 32, 36, 40))
    return Image.alpha_composite(Image.fromarray(arr.astype(np.uint8), "RGBA"), layer)


def make_glass() -> Image.Image:
    """净玻璃：顶亮底暗反射渐变 + 每格色差 + 框格；不透明贴片。"""
    base = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 255))
    img = _glass_grid(base, 7, light=(92, 108, 122), dark=(42, 48, 54))
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    _frame(d, frame_color=(128, 130, 132), mullion=12, border=20)
    return Image.alpha_composite(img, layer).convert("RGB")


def make_curtain() -> Image.Image:
    """幕墙玻璃：淡蓝灰半透明 + 竖梃横梁 + 室内暗块；alpha 控透光（RGBA）。"""
    base = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 150))
    img = _glass_grid(base, 19, light=(96, 110, 122), dark=(46, 54, 60), alpha_base=150)
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    local = np.random.default_rng(19)
    for _ in range(4):
        x = int(local.integers(60, SIZE - 160)); y = int(local.integers(80, SIZE - 160))
        w = int(local.integers(90, 170)); h = int(local.integers(70, 120))
        d.rectangle([x, y, x + w, y + h], fill=(28, 32, 36, 80))
    _frame(d, frame_color=(52, 56, 60), mullion=12, border=20)
    img = Image.alpha_composite(img, layer)
    return img.convert("RGBA")


def _lit_panes(warm: bool) -> Image.Image:
    base = np.array([26, 20, 16], dtype=np.float32) if warm else np.array([20, 24, 28], dtype=np.float32)
    light = np.array([206, 146, 72], dtype=np.float32) if warm else np.array([112, 144, 176], dtype=np.float32)
    arr = np.tile(base, (SIZE, SIZE, 1))
    img = Image.fromarray(arr.astype(np.uint8), "RGB")
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    local = np.random.default_rng(11 if warm else 23)
    cells = [(c, r) for r in range(2) for c in range(3)]
    perm = local.permutation(len(cells))
    lit = {cells[i] for i in perm[:3]}
    cw, ch = SIZE // 3, SIZE // 2
    for (c, r) in cells:
        x0, y0 = c * cw, r * ch
        if (c, r) in lit:
            d.rectangle([x0 + 14, y0 + 14, x0 + cw - 14, y0 + ch - 14],
                        fill=tuple(int(v) for v in light) + (235,))
            for yy in range(y0 + 24, y0 + ch - 20, 18):
                d.rectangle([x0 + 16, yy, x0 + cw - 16, yy + 5], fill=(20, 16, 12, 90))
    _frame(d, frame_color=(34, 30, 26) if warm else (30, 32, 34))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def make_boarded() -> Image.Image:
    arr = np.tile(np.array([22, 24, 26], dtype=np.float32), (SIZE, SIZE, 1))
    img = Image.fromarray(arr.astype(np.uint8), "RGB")
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    local = np.random.default_rng(31)
    for _ in range(7):
        x = int(local.integers(0, SIZE)); y = int(local.integers(0, SIZE))
        pts = [(x, y)]
        for _ in range(int(local.integers(3, 6))):
            x += int(local.integers(-60, 60)); y += int(local.integers(-60, 60))
            pts.append((x, y))
        d.line(pts, fill=(70, 74, 78, 150), width=2)
    planks = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    pd = ImageDraw.Draw(planks, "RGBA")
    for i, ang in enumerate((-18, 4, 22)):
        pd.rectangle([SIZE * 0.12, SIZE * (0.36 + 0.14 * i), SIZE * 0.88, SIZE * (0.46 + 0.14 * i)],
                     fill=(96, 72, 48, 235), outline=(64, 46, 30, 255), width=3)
    planks = planks.rotate(12, resample=Image.Resampling.BICUBIC, center=(SIZE / 2, SIZE / 2))
    layer = Image.alpha_composite(layer, planks)
    d = ImageDraw.Draw(layer, "RGBA")
    for x in (SIZE * 0.2, SIZE * 0.8):
        for y in (SIZE * 0.40, SIZE * 0.54, SIZE * 0.68):
            d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(28, 22, 16, 255))
    _frame(d, frame_color=(40, 36, 32))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


# ------------------------- 写盘 -------------------------

def write_vtf(path: Path, img: Image.Image, fmt: ImageFormats, normal: bool, alpha: bool = False) -> None:
    """srctools 落盘 VTF 7.4，带 mip 链；alpha 材质 DXT5 保留透明通道。"""
    w, h = img.size
    if normal:
        vtf = VTF(w, h, version=(7, 4), flags=VTFFlags.NORMAL | VTFFlags.HINT_DXT5,
                  fmt=ImageFormats.DXT5, bump_scale=1.0)
    elif alpha:
        vtf = VTF(w, h, version=(7, 4), fmt=ImageFormats.DXT5)
    else:
        vtf = VTF(w, h, version=(7, 4), fmt=fmt)
    frame = vtf.get()
    frame.copy_from(img.convert("RGBA").tobytes(), ImageFormats.RGBA8888)
    vtf.compute_mipmaps()
    with path.open("wb") as f:
        vtf.save(f)


def build_vmt(name: str, cfg: dict) -> str:
    lines = [f'"{cfg["shader"]}"', "{", f'\t"$basetexture" "coord2map/{name}"']
    if cfg["normal_src"] != "none":
        lines.append(f'\t"$bumpmap" "coord2map/{name}_n"')
    lines.append(f'\t"$surfaceprop" "{cfg["surfaceprop"]}"')
    if cfg["phong"]:
        exp, boost, tint = cfg["phong"]
        lines += [
            '\t"$phong" "1"',
            f'\t"$phongexponent" "{exp:g}"',
            f'\t"$phongboost" "{boost:g}"',
            f'\t"$phongtint" "[{tint[0]:g} {tint[1]:g} {tint[2]:g}]"',
            '\t"$phongfresnelranges" "[0.05 0.2 0.5]"',
        ]
    if cfg["shader"] == "LightmappedGeneric" and name == "brick":
        lines.append('\t"$ssbump" "1"')
    if cfg.get("translucent"):
        lines.append('\t"$translucent" "1"')
    if cfg.get("nocull"):
        lines.append('\t"$nocull" "1"')
    lines += ['\t"%keywords" "l4d2,city,facade"', "}", ""]
    return "\n".join(lines)


def make_albedo(name: str, cfg: dict) -> Image.Image:
    if cfg["photo"] is not None:
        asset, target, sat, bright, contrast = cfg["photo"]
        img = photo_color(asset, target, sat, bright, contrast,
                          src_share=cfg.get("src_share", 0.55),
                          levels=tuple(cfg.get("levels", (0, 255))))
    else:
        img = {
            "glass": make_glass,
            "lit_warm": lambda: _lit_panes(True),
            "lit_cool": lambda: _lit_panes(False),
            "boarded": make_boarded,
            "curtain": make_curtain,
        }[cfg["procedural"]]()
    if cfg.get("procedural") == "concrete":
        img = overlay_concrete(img)
    if cfg.get("procedural") == "roof":
        img = overlay_roof(img)
    if cfg.get("procedural") == "brick":
        img = overlay_brick(img)
    if cfg.get("procedural") == "metal_panel":
        img = overlay_metal_panel(img)
    if cfg.get("grime"):
        img = add_grime(img, cfg["grime"], 12, sum(map(ord, name)) % 7)
    if cfg.get("rust"):
        img = add_rust(img, cfg["rust"])
    if cfg.get("contrast_mid"):
        img = contrast_mid(img, cfg["contrast_mid"])
    return img


def main() -> None:
    PREVIEW.mkdir(parents=True, exist_ok=True)
    BACKUP.mkdir(parents=True, exist_ok=True)
    REPO_MAT.mkdir(parents=True, exist_ok=True)
    GAME_MAT.mkdir(parents=True, exist_ok=True)

    for name in ["brick", "facade_concrete", "roof", "shopfront", "window_glass"]:
        for ext in ("vmt", "vtf"):
            src = REPO_MAT / f"{name}.{ext}"
            if src.exists():
                shutil.copy2(src, BACKUP / src.name)

    manifest = []
    for name, cfg in RECIPES.items():
        albedo = make_albedo(name, cfg)
        normal = None
        if cfg["normal_src"] == "photo":
            normal = photo_normal(cfg["normal_asset"], cfg["normal_strength"])
        elif cfg["normal_src"] == "height":
            normal = height_normal(albedo, cfg["normal_strength"])
        write_vtf(REPO_MAT / f"{name}.vtf", albedo, ImageFormats.DXT1, normal=False,
                  alpha=bool(cfg.get("alpha")))
        if normal is not None:
            write_vtf(REPO_MAT / f"{name}_n.vtf", normal, ImageFormats.DXT5, normal=True)
        (REPO_MAT / f"{name}.vmt").write_text(build_vmt(name, cfg), encoding="ascii")
        albedo.save(PREVIEW / f"{name}.png")
        if normal is not None:
            normal.save(PREVIEW / f"{name}_n.png")
        shutil.copy2(REPO_MAT / f"{name}.vtf", GAME_MAT / f"{name}.vtf")
        if normal is not None:
            shutil.copy2(REPO_MAT / f"{name}_n.vtf", GAME_MAT / f"{name}_n.vtf")
        shutil.copy2(REPO_MAT / f"{name}.vmt", GAME_MAT / f"{name}.vmt")
        manifest.append({
            "name": f"coord2map/{name}",
            "source": cfg["photo"][0] if cfg["photo"] else "procedural",
            "size": f"{SIZE}x{SIZE}",
            "albedo_fmt": "DXT5" if cfg.get("alpha") else "DXT1",
            "normal_fmt": "DXT5" if normal is not None else "none",
            "shader": cfg["shader"],
            "surfaceprop": cfg["surfaceprop"],
            "phong": cfg["phong"],
        })
        print(f"{name:20s} {cfg['shader']:18s} {cfg['surfaceprop']:9s} ok", flush=True)

    (WORK / "r565_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print("manifest ->", WORK / "r565_manifest.json", flush=True)


if __name__ == "__main__":
    main()
