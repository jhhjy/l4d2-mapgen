# R82：真实感材质升级
# 思路：以 ambientCG 的 CC0 实拍材质打底，保留 R81 的主题调色和窗洞布局；
# 同时为全部可见表面补法线贴图，并给金属/玻璃加法线高光参数。
from __future__ import annotations

import math
import re
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps
from srctools.vtf import VTF, VTFFlags, ImageFormats

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
OUT = GAME / "materials" / "coord2map"
R81 = ROOT / "reports" / "r81_materials"
CC0 = ROOT / "assets" / "r82_cc0"
PREVIEW = ROOT / "reports" / "r82_materials"
SIZE = 512
rng = np.random.default_rng(20261129)

PREVIEW.mkdir(parents=True, exist_ok=True)

# 实拍底图：asset -> 目标中间调、饱和度/亮度/对比度
# target 是中间调，不是死板的纯色；保留照片明暗细节。
PHOTO = {
    "city_ground":          ("Asphalt033",        (62, 64, 66), 0.18, 0.82, 1.06),
    "city_asphalt_plain":   ("Asphalt033",        (58, 60, 62), 0.18, 0.80, 1.06),
    "city_sidewalk":        ("Concrete034",       (96, 98, 100), 0.12, 0.86, 1.04),
    "city_facade_concrete": ("Concrete034",       (76, 80, 84), 0.12, 0.82, 1.04),
    "city_wall_brick":      ("Bricks060",         (106, 102, 96), 0.38, 0.84, 1.04),
    "city_metal":           ("CorrugatedSteel009",(66, 72, 80), 0.22, 0.82, 1.05),
    "city_facade_brick":    ("Bricks060",         (104, 100, 92), 0.30, 0.86, 1.00),  # 只做低透明度叠加
    "city_facade_office":   ("Concrete034",       (90, 96, 104), 0.16, 0.82, 1.00),  # 只做低透明度叠加

    "metro_wall_tile":      ("Tiles141",           (102, 110, 106), 0.22, 0.82, 1.05),
    "metro_facade":         ("Concrete034",       (90, 94, 98), 0.10, 0.82, 1.04),
    "metro_plaster":        ("Plaster001",        (108, 102, 92), 0.22, 0.88, 1.04),
    "metro_floor":          ("Tiles141",           (74, 78, 78), 0.16, 0.74, 1.04),
    "metro_ceiling":        ("Metal032",          (78, 82, 86), 0.12, 0.78, 1.02),

    "maze_wall_metal":      ("CorrugatedSteel009",(58, 62, 66), 0.22, 0.78, 1.06),
    "maze_concrete":        ("Concrete034",       (78, 80, 82), 0.10, 0.78, 1.04),
    "maze_floor":           ("Metal032",          (42, 44, 46), 0.12, 0.66, 1.04),
    "maze_ceiling":         ("Metal032",          (56, 60, 64), 0.12, 0.72, 1.02),
    "maze_rock":            ("Rock064",           (64, 66, 62), 0.25, 0.74, 1.04),

    "island_sand":          ("Ground054",         (150, 136, 105), 0.34, 0.92, 1.04),
    "island_grass":         ("Grass005",          (68, 88, 48), 0.55, 0.86, 1.02),
    "island_concrete":      ("Concrete034",       (104, 100, 92), 0.18, 0.88, 1.04),
    "island_wood":          ("WoodFloor040",      (88, 68, 48), 0.28, 0.84, 1.04),
    "island_metal":         ("CorrugatedSteel009",(76, 78, 80), 0.22, 0.82, 1.05),
    "island_plaster":       ("Plaster001",        (114, 108, 98), 0.24, 0.92, 1.04),

    "wheat_soil":           ("Ground111",         (80, 64, 46), 0.28, 0.84, 1.04),
    "wheat_grass":          ("Grass005",          (94, 100, 58), 0.55, 0.86, 1.02),
    "wheat_road":           ("Ground111",         (74, 60, 46), 0.22, 0.82, 1.04),
    "wheat_rut":            ("Ground111",         (58, 48, 36), 0.16, 0.78, 1.04),
    "barn_weathered":       ("WoodFloor040",      (98, 90, 78), 0.18, 0.84, 1.02),
    "barn_metal":           ("CorrugatedSteel009",(92, 62, 46), 0.32, 0.82, 1.06),
    "barn_wood":            ("WoodFloor040",      (74, 58, 42), 0.28, 0.82, 1.04),
    "wheat_roof":           ("CorrugatedSteel009",(48, 48, 46), 0.12, 0.72, 1.02),
    "wheat_brick":          ("Bricks060",         (96, 78, 68), 0.28, 0.82, 1.04),
    "roof_dark":            ("Metal032",          (46, 48, 50), 0.12, 0.72, 1.02),
}

# 保留 R81 图案、只叠加照片细节的材料：低透明度，避免破坏窗洞/横道/警示条
OVERLAY = {
    "city_facade_brick": 0.24,
    "city_facade_office": 0.18,
    "city_sidewalk": 0.58,        # 保留方砖缝
    "maze_hazard": 0.12,          # 保留黄黑斜纹
}

# 法线来源：photo=用实拍 NormalGL；height=从最终 albedo 推；glass=极弱平法线
NORMAL_SOURCE = {
    "city_facade_brick": "height",
    "city_facade_office": "height",
    "city_facade_glass": "height",
    "city_crosswalk": "photo_asphalt",
    "city_lane_mark": "photo_asphalt",
    "city_glass": "height",
    "city_window_glass": "height",
    "city_window_lit": "none",
    "maze_hazard": "height",
    "maze_vent": "height",
    "wheat_stubble": "photo_ground",
}

NORMAL_STRENGTH = {
    "city_ground": 0.85,
    "city_sidewalk": 0.90,
    "city_facade_concrete": 0.85,
    "city_wall_brick": 1.10,
    "city_metal": 1.25,
    "city_facade_brick": 0.95,
    "city_facade_office": 0.80,
    "city_facade_glass": 0.30,
    "city_crosswalk": 0.55,
    "city_lane_mark": 0.45,
    "city_glass": 0.22,
    "city_window_glass": 0.20,
    "metro_wall_tile": 1.00,
    "metro_facade": 0.85,
    "metro_plaster": 0.80,
    "metro_floor": 0.95,
    "metro_ceiling": 0.90,
    "maze_wall_metal": 1.30,
    "maze_hazard": 0.70,
    "maze_vent": 1.00,
    "maze_rock": 1.10,
    "maze_concrete": 0.90,
    "maze_floor": 0.85,
    "maze_ceiling": 0.85,
    "island_sand": 0.80,
    "island_grass": 0.65,
    "island_concrete": 0.90,
    "island_wood": 0.90,
    "island_metal": 1.20,
    "island_plaster": 0.85,
    "wheat_soil": 0.95,
    "wheat_stubble": 0.80,
    "wheat_grass": 0.65,
    "wheat_road": 0.90,
    "wheat_rut": 0.85,
    "barn_weathered": 0.90,
    "barn_metal": 1.25,
    "barn_wood": 0.95,
    "wheat_roof": 1.10,
    "wheat_brick": 1.00,
    "roof_dark": 0.90,
}

# 高光：只给金属/玻璃；混凝土/砖/木保持哑光，避免塑料感。
PHONG = {
    "city_metal": (14.0, 0.32, (0.52, 0.56, 0.60)),
    "metro_ceiling": (18.0, 0.28, (0.48, 0.50, 0.52)),
    "maze_wall_metal": (12.0, 0.35, (0.46, 0.48, 0.50)),
    "maze_floor": (24.0, 0.30, (0.42, 0.44, 0.46)),
    "maze_ceiling": (18.0, 0.28, (0.42, 0.44, 0.46)),
    "island_metal": (12.0, 0.30, (0.46, 0.44, 0.40)),
    "barn_metal": (10.0, 0.32, (0.50, 0.38, 0.30)),
    "wheat_roof": (16.0, 0.28, (0.40, 0.40, 0.40)),
    "roof_dark": (18.0, 0.26, (0.38, 0.40, 0.42)),
    "city_glass": (90.0, 0.42, (0.48, 0.56, 0.64)),
    "city_facade_glass": (70.0, 0.36, (0.42, 0.50, 0.58)),
    "city_window_glass": (80.0, 0.32, (0.38, 0.46, 0.56)),
}


def photo_color(asset: str, target, sat=1.0, bright=1.0, contrast=1.0) -> Image.Image:
    """把 CC0 照片压成主题中间调，保留照片的骨料/划痕/木纹。"""
    color_path = CC0 / asset / f"{asset}_1K-JPG_Color.jpg"
    im = Image.open(color_path).convert("RGB").resize((SIZE, SIZE), Image.Resampling.LANCZOS)
    im = ImageEnhance.Color(im).enhance(sat)
    im = ImageEnhance.Contrast(im).enhance(contrast)
    im = ImageEnhance.Brightness(im).enhance(bright)
    arr = np.array(im, dtype=np.float32)
    lum = arr.mean(axis=2, keepdims=True)
    factor = 0.34 + 0.86 * (lum / 255.0)
    tint = np.array(target, dtype=np.float32)[None, None, :] * factor
    out = tint * 0.84 + arr * 0.16
    out = np.clip(out, 0, 255)
    return Image.fromarray(out.astype(np.uint8), "RGB")


def photo_normal(asset: str, strength: float) -> Image.Image:
    """读取 CC0 的 OpenGL 法线，缩到 512，按强度压平/加强。"""
    path = CC0 / asset / f"{asset}_1K-JPG_NormalGL.jpg"
    im = Image.open(path).convert("RGB").resize((SIZE, SIZE), Image.Resampling.LANCZOS)
    arr = np.array(im, dtype=np.float32)
    arr = 128.0 + (arr - 128.0) * strength
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def height_normal(img: Image.Image, strength: float) -> Image.Image:
    """从 albedo 亮度推法线：砖缝/窗洞/格栅的暗部会变成凹槽。"""
    gray = img.convert("L").filter(ImageFilter.GaussianBlur(0.7))
    h = np.array(gray, dtype=np.float32)
    # 去掉大尺度亮度差，只保留边缘，避免整面墙被推成斜坡
    low = np.array(gray.filter(ImageFilter.GaussianBlur(24)), dtype=np.float32)
    h = h - low * 0.35
    gy, gx = np.gradient(h)
    nx = -gx * strength
    ny = gy * strength
    nz = np.full_like(nx, 255.0)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx, ny, nz = nx / ln, ny / ln, nz / ln
    normal = np.stack([nx, ny, nz], axis=2)
    normal = (normal * 0.5 + 0.5) * 255.0
    return Image.fromarray(np.clip(normal, 0, 255).astype(np.uint8), "RGB")


def knock_highlights(img: Image.Image, high=150, mid=118, high_scale=0.58, mid_scale=0.80) -> Image.Image:
    """把旧夜景立面残留的奶油白柱/白框压成旧灰，避免夜景里像自发光白板。"""
    arr = np.array(img, dtype=np.float32)
    lum = arr.mean(axis=2)
    arr[lum > high] *= high_scale
    band = (lum > mid) & (lum <= high)
    arr[band] *= mid_scale
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def weather_paint(img: Image.Image, cutoff=100, scale=0.84) -> Image.Image:
    """横道/车道线做旧：把纯白漆压到旧灰，并保留照片沥青底。"""
    arr = np.array(img, dtype=np.float32)
    lum = arr.mean(axis=2)
    mask = lum > cutoff
    arr[mask] *= scale
    # 局部掉漆：随机小孔洞回到沥青色
    rnd = np.random.default_rng(20261129)
    holes = rnd.random((SIZE, SIZE)) < 0.035
    mask_holes = mask & holes
    arr[mask_holes] = arr[mask_holes] * 0.45 + np.array([58, 58, 60], dtype=np.float32) * 0.55
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def add_grime(img: Image.Image, amount=0.12, streaks=14, seed=0) -> Image.Image:
    """低频污斑 + 自上而下的雨痕；只做很轻，避免把材质弄成花脸。"""
    local = np.random.default_rng(20261129 + seed) if seed else rng
    arr = np.array(img, dtype=np.float32)
    raw = local.normal(0, 1, (SIZE, SIZE)).astype(np.float32)
    raw = np.array(Image.fromarray(((raw - raw.min()) / max(1e-6, raw.max() - raw.min()) * 255).astype(np.uint8))
                   .filter(ImageFilter.GaussianBlur(24)), dtype=np.float32) / 255.0
    arr *= (1.0 - amount * raw)[:, :, None]
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer, "RGBA")
    for _ in range(streaks):
        x = int(local.integers(0, SIZE))
        w = int(local.integers(1, 9))
        y0 = int(local.integers(0, SIZE // 2))
        h = int(local.integers(90, SIZE - y0))
        draw.rectangle([x, y0, x + w, y0 + h], fill=(28, 30, 30, int(local.integers(8, 22))))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def add_cracks(img: Image.Image, count=18, alpha=48) -> Image.Image:
    """横道/人行道的细小裂纹与沥青补丁。"""
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer, "RGBA")
    for _ in range(count):
        x = int(rng.integers(0, SIZE)); y = int(rng.integers(0, SIZE))
        pts = [(x, y)]
        for _ in range(int(rng.integers(3, 7))):
            x += int(rng.integers(-18, 18)); y += int(rng.integers(-16, 16))
            pts.append((x, y))
        draw.line(pts, fill=(18, 18, 20, alpha), width=1)
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def add_rust(img: Image.Image, count=10) -> Image.Image:
    """金属边的少量锈斑；照片本身已有锈，这里只补局部。"""
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer, "RGBA")
    for _ in range(count):
        x = int(rng.integers(0, SIZE)); y = int(rng.integers(0, SIZE))
        r = int(rng.integers(6, 34))
        draw.ellipse([x, y, x + r, y + int(r * 0.55)], fill=(96, 50, 26, int(rng.integers(10, 24))))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def gradient_glass(img: Image.Image) -> Image.Image:
    """玻璃从上到下压暗；上部留一点冷色天空感，不刷成白板。"""
    arr = np.array(img, dtype=np.float32)
    grad = np.linspace(1.10, 0.74, SIZE, dtype=np.float32)[:, None, None]
    arr = arr * grad
    # 冷色天空在顶部轻微染色
    sky = np.array([24, 34, 44], dtype=np.float32)
    top = np.linspace(0.0, 1.0, SIZE, dtype=np.float32)[:, None, None]
    arr = arr * (1.0 - 0.10 * (1.0 - top)) + sky[None, None, :] * (0.10 * (1.0 - top))
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def make_albedo(name: str) -> Image.Image:
    src = R81 / f"{name}.png"
    if src.exists():
        base = Image.open(src).convert("RGB").resize((SIZE, SIZE))
    else:
        # city_asphalt_plain 是 R80 遗留材质，不在 R81 42 张预览里
        base = Image.new("RGB", (SIZE, SIZE), (58, 60, 62))
    if name in PHOTO:
        photo = photo_color(*PHOTO[name])
        if name in OVERLAY:
            base = Image.blend(base, photo, OVERLAY[name])
        else:
            base = photo
    elif name == "city_crosswalk":
        # 保留 R81 白色横道；只把深色沥青底换成实拍沥青
        photo = photo_color("Asphalt033", (62, 64, 66), 0.18, 0.82, 1.06)
        mask = base.convert("L").point(lambda v: 255 if v > 108 else 0)
        mask = mask.filter(ImageFilter.GaussianBlur(1.2))
        base = Image.composite(base, photo, mask)
        base = add_cracks(base, 22, 42)
        base = weather_paint(base, 100, 0.84)
    elif name == "city_lane_mark":
        photo = photo_color("Asphalt033", (62, 64, 66), 0.18, 0.82, 1.06)
        mask = base.convert("L").point(lambda v: 255 if v > 120 else 0)
        mask = mask.filter(ImageFilter.GaussianBlur(1.0))
        base = Image.composite(base, photo, mask)
        base = add_cracks(base, 14, 36)
        base = weather_paint(base, 112, 0.86)
    elif name == "wheat_stubble":
        photo = photo_color("Ground111", (86, 70, 46), 0.24, 0.84, 1.04)
        mask = base.convert("L").point(lambda v: 255 if v > 100 else 0)
        mask = mask.filter(ImageFilter.GaussianBlur(1.0))
        base = Image.composite(base, photo, mask)
    elif name == "city_facade_glass":
        base = ImageEnhance.Brightness(base).enhance(0.82)
        base = ImageEnhance.Color(base).enhance(0.55)
        base = Image.blend(base, ImageOps.colorize(base.convert("L"), (10, 18, 26), (74, 94, 112)), 0.25)
    elif name in ("city_glass", "city_window_glass"):
        base = gradient_glass(base)
    elif name == "city_window_lit":
        pass
    elif name == "maze_vent":
        base = ImageEnhance.Contrast(base).enhance(0.82)
        base = add_rust(base, 6)

    # 旧图立面残留的奶油白柱/白窗框：再压一档，夜景里不能像自发光白板
    if name in {"city_facade_brick", "city_facade_office", "city_facade_glass"}:
        base = knock_highlights(base, 145, 112, 0.56, 0.78)

    # 轻污渍：混凝土/砖/瓦/木/土；玻璃和亮窗不碰
    if name not in {"city_glass", "city_facade_glass", "city_window_glass", "city_window_lit"}:
        if name.startswith(("city_", "metro_")) or name in {
            "island_concrete", "island_plaster", "island_wood", "wheat_soil",
            "wheat_stubble", "wheat_road", "wheat_rut", "barn_weathered",
            "barn_wood", "wheat_brick", "maze_concrete", "maze_rock",
        }:
            base = add_grime(base, 0.10, 12, sum(map(ord, name)) % 7)
    if name in {"city_metal", "maze_wall_metal", "island_metal", "barn_metal", "maze_vent"}:
        base = add_rust(base, 8)
    return base


def normal_for(name: str, albedo: Image.Image) -> tuple[Image.Image, float]:
    src = NORMAL_SOURCE.get(name, "photo")
    strength = NORMAL_STRENGTH.get(name, 0.8)
    if src == "none":
        return None, 0.0
    if src == "height":
        return height_normal(albedo, strength), 1.0
    if src == "photo_asphalt":
        return photo_normal("Asphalt033", strength), 1.0
    if src == "photo_ground":
        return photo_normal("Ground111", strength), 1.0
    if name in PHOTO:
        return photo_normal(PHOTO[name][0], strength), 1.0
    # 没有照片来源的保留图案材质，用亮度推
    return height_normal(albedo, strength), 1.0


def save_material(name: str, img: Image.Image, normal: Image.Image | None) -> None:
    """保存 DXT1 albedo + DXT5 法线 + VMT。"""
    img = img.convert("RGB")
    vtf = VTF(SIZE, SIZE, version=(7, 4), fmt=ImageFormats.DXT1)
    frame = vtf.get()
    frame.copy_from(img.convert("RGBA").tobytes(), ImageFormats.RGBA8888)
    vtf.compute_mipmaps()
    with (OUT / f"{name}.vtf").open("wb") as f:
        vtf.save(f)
    img.save(PREVIEW / f"{name}.png")

    if normal is not None:
        n = normal.convert("RGB")
        nvtf = VTF(SIZE, SIZE, version=(7, 4), flags=VTFFlags.NORMAL | VTFFlags.HINT_DXT5,
                   fmt=ImageFormats.DXT5, bump_scale=1.0)
        nframe = nvtf.get()
        nframe.copy_from(n.convert("RGBA").tobytes(), ImageFormats.RGBA8888)
        nvtf.compute_mipmaps()
        with (OUT / f"{name}_n.vtf").open("wb") as f:
            nvtf.save(f)

    old = OUT / f"{name}.vmt"
    surface = "concrete"
    if old.exists():
        m = re.search(r'"\$surfaceprop"\s+"([^"]+)"', old.read_text(encoding="ascii", errors="ignore"))
        if m:
            surface = m.group(1)
    vmt_type = "UnlitGeneric" if name == "city_window_lit" else "LightmappedGeneric"
    lines = [f'"{vmt_type}"', "{", f'\t"$basetexture" "coord2map/{name}"']
    if normal is not None:
        lines.append(f'\t"$bumpmap" "coord2map/{name}_n"')
    lines.append(f'\t"$surfaceprop" "{surface}"')
    if name in PHONG:
        exp, boost, tint = PHONG[name]
        lines += [
            '\t"$phong" "1"',
            f'\t"$phongexponent" "{exp:g}"',
            f'\t"$phongboost" "{boost:g}"',
            f'\t"$phongtint" "[{tint[0]:g} {tint[1]:g} {tint[2]:g}]"',
            '\t"$phongfresnelranges" "[0.05 0.2 0.5]"',
        ]
    lines += ['\t"%keywords" l4d2', "}", ""]
    old.write_text("\n".join(lines), encoding="ascii")
    print(f"{name:24s} {surface:9s} {(OUT / (name + '.vtf')).stat().st_size:>7} "
          f"n={(OUT / (name + '_n.vtf')).stat().st_size if normal is not None else 0}", flush=True)


def main() -> None:
    # 只读 R81 预览，不覆盖备份
    names = sorted(p.stem for p in R81.glob("*.png") if p.name != "_contact_sheet.png")
    # 城市路面仍有 1,076 面使用 R80 的 city_asphalt_plain，本轮一并换成实拍沥青
    if (OUT / "city_asphalt_plain.vmt").exists():
        names.append("city_asphalt_plain")
    assert len(names) == 43, f"expected 43 R82 materials, got {len(names)}"
    for name in names:
        albedo = make_albedo(name)
        normal, _ = normal_for(name, albedo)
        save_material(name, albedo, normal)

    # 拼图：42 张，含法线提示
    thumbs = [p for p in sorted(PREVIEW.glob("*.png")) if p.name != "_contact_sheet.png"]
    cols = 6
    thumb = 220
    rows = math.ceil(len(thumbs) / cols)
    sheet = Image.new("RGB", (cols * thumb, rows * thumb), (20, 22, 24))
    for i, p in enumerate(thumbs):
        im = Image.open(p).resize((thumb, thumb), Image.Resampling.LANCZOS)
        sheet.paste(im, ((i % cols) * thumb, (i // cols) * thumb))
    sheet.save(PREVIEW / "_contact_sheet.png")
    print("contact sheet:", PREVIEW / "_contact_sheet.png", flush=True)


if __name__ == "__main__":
    main()
