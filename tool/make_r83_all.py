# -*- coding: utf-8 -*-
"""R83/R84/R85：把 BSP 里真正用到的 59 个 coord2map 材质全部做成照片质感。

R82 只覆盖了 43 个材质，漏掉了 shopfront / sidewalk_tile / barn_roof /
barn_red / barn_door / window_glass 和 12 张 door_plate。
R83 补齐 59 个；R84 把 city_wall_brick 压到 0.50、麦田 prop 压到 [0.58 0.53 0.39]；
R85 再把 city_facade_office 压到 0.28、city_wall_brick 压到 0.42 并补细雨痕，
门牌数字从 160px 缩到 128px、加四颗黄铜螺钉；R86 把 city_facade_concrete 压到 0.46，
修掉楼底那条被旧 lightmap 顶白的混凝土横带。R87 做全地图共性磨损：
麦田压高光、迷宫金属墙加竖向板缝与锈迹、地铁瓷砖/石膏加污渍、
海岛沙草加干斑与土壤斑，所有改动仍只走材质纹理，不动 BSP。
"""
from __future__ import annotations

import json
import random
import shutil
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps
from srctools.bsp import BSP
from srctools.vtf import VTF, ImageFormats, VTFFlags

# 复用 R82 的照片调色和法线工具
import make_r82_realistic as gen

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME_MAT = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map")
PROP_MAT = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\models\props_foliage")
R82_PREVIEW = ROOT / "reports" / "r82_materials"
OUT_PREVIEW = ROOT / "reports" / "r83_materials"
BACKUP = ROOT / "maps" / "r87_materials_before"
SIZE = 512

OUT_PREVIEW.mkdir(parents=True, exist_ok=True)
BACKUP.mkdir(parents=True, exist_ok=True)

MAPS = [
    "skyscraper_c1", "skyscraper_c2", "skyscraper_c3",
    "metro_c1", "metro_c2", "metro_c3",
    "maze_alone", "maze_c2", "maze_c3",
    "island_c1", "island_c2", "island_c3",
    "wheat_c1", "wheat_c2", "wheat_c3",
]

# 新补材质的照片来源：asset, target, sat, brightness, contrast
NEW_PHOTO = {
    "shopfront": ("Tiles141", (52, 58, 60), 0.16, 0.66, 1.04),
    "sidewalk_tile": ("Concrete034", (98, 100, 102), 0.12, 0.86, 1.04),
    "barn_roof": ("CorrugatedSteel009", (58, 55, 49), 0.14, 0.76, 1.06),
    "barn_red": ("WoodFloor040", (112, 44, 32), 0.46, 0.82, 1.04),
    "barn_door": ("WoodFloor040", (72, 54, 38), 0.30, 0.82, 1.04),
}

# 新补材质的 VMT 高光：店面玻璃/窗玻璃才有，其他保持哑光
EXTRA_PHONG = {
    "shopfront": (48.0, 0.34, (0.34, 0.40, 0.44)),
    "window_glass": (80.0, 0.32, (0.38, 0.46, 0.56)),
    # R87：地铁釉面瓷砖补一层很弱的高光，强度只做“潮气反光”，不做镜面。
    "metro_wall_tile": (9.0, 0.09, (0.38, 0.41, 0.43)),
}


def scan_materials() -> list[str]:
    """从 15 张 BSP 的面材质表里取实际使用到的 coord2map 材质。"""
    c: Counter = Counter()
    for m in MAPS:
        p = ROOT / "maps" / "campaign" / f"{m}.bsp"
        if not p.exists():
            p = ROOT / "maps" / f"{m}.bsp"
        b = BSP(p)
        for f in b.faces:
            if f.area > 0 and f.texinfo._info.mat.lower().startswith("coord2map/"):
                c[f.texinfo._info.mat.split("/", 1)[1].lower()] += 1
    return sorted(c)


def backup_all(names: list[str]) -> None:
    """备份 R82 的 VMT/VTF/法线，缺失文件跳过。"""
    for name in names:
        for suffix in (".vmt", ".vtf", "_n.vtf"):
            src = GAME_MAT / f"{name}{suffix}"
            if src.exists():
                dst = BACKUP / src.name
                if not dst.exists():
                    shutil.copy2(src, dst)
    # 小麦 prop 的 VMT 也单独留一份
    src = PROP_MAT / "wheatfield01.vmt"
    if src.exists():
        shutil.copy2(src, BACKUP / "wheatfield01.vmt")


def dim_city_pilasters(img: Image.Image) -> Image.Image:
    """只压城市砖立面里的灰色壁柱/砖缝，红砖和黑窗保持原样。"""
    arr = np.array(img, dtype=np.float32)
    mx = arr.max(axis=2)
    mn = arr.min(axis=2)
    sat = (mx - mn) / np.maximum(mx, 1.0)
    lum = arr.mean(axis=2)
    # 低饱和 + 中高亮度：就是旧贴图里的灰白壁柱、白框和砖缝
    mask = (sat < 0.11) & (lum > 55)
    arr[mask] *= 0.52
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def adjust_island_wood(img: Image.Image) -> Image.Image:
    """海岛木地板：降橙、压暗一点，让木板像旧木头而不是橙漆。"""
    img = ImageEnhance.Color(img).enhance(0.72)
    img = ImageEnhance.Brightness(img).enhance(0.88)
    img = ImageEnhance.Contrast(img).enhance(1.04)
    return img


def macro_patches(img: Image.Image, seed: int, color: tuple[int, int, int],
                  alpha: int = 24, count: int = 18,
                  rmin: int = 36, rmax: int = 150,
                  blur: int = 30) -> Image.Image:
    """大尺度色斑：打散海岛草地/沙地的均匀感。

    对每个斑点在 3×3 个平铺偏移上各画一次，保证 512 贴图接缝处也能连续。
    """
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer, "RGBA")
    local = random.Random(seed)
    for _ in range(count):
        x = local.randint(0, SIZE - 1)
        y = local.randint(0, SIZE - 1)
        r = local.randint(rmin, rmax)
        ry = int(r * local.uniform(0.55, 0.95))
        fill = (*color, local.randint(max(4, alpha - 8), alpha + 8))
        for ox in (-SIZE, 0, SIZE):
            for oy in (-SIZE, 0, SIZE):
                draw.ellipse([x + ox - r, y + oy - ry, x + ox + r, y + oy + ry], fill=fill)
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def macro_noise(img: Image.Image, seed: int, color: tuple[int, int, int],
                strength: int = 48, coarse: int = 8, fine: int = 28,
                threshold: float = 0.42) -> Image.Image:
    """用两级低频噪声做大块色斑。

    比高斯模糊椭圆更自然：不会把整张图的 alpha 抹平成一层均匀色，
    而是留下不规则的干草片/裸土片边缘，适合远景大三角面。
    """
    rnd = random.Random(seed)
    low = Image.new("L", (coarse, coarse))
    low.putdata([rnd.randint(0, 255) for _ in range(coarse * coarse)])
    mid = Image.new("L", (fine, fine))
    mid.putdata([rnd.randint(0, 255) for _ in range(fine * fine)])
    low = low.resize((SIZE, SIZE), Image.Resampling.BICUBIC)
    mid = mid.resize((SIZE, SIZE), Image.Resampling.BICUBIC)
    n_low = np.asarray(low, dtype=np.float32) / 255.0
    n_mid = np.asarray(mid, dtype=np.float32) / 255.0
    noise = n_low * 0.62 + n_mid * 0.38
    noise = (noise - noise.min()) / max(1e-6, noise.max() - noise.min())
    alpha = np.clip((noise - threshold) / max(1e-6, 1.0 - threshold), 0, 1) * strength
    base = np.asarray(img.convert("RGB"), dtype=np.float32)
    col = np.array(color, dtype=np.float32)
    a = (alpha / 255.0)[..., None]
    out = base * (1.0 - a) + col * a
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def add_shell_specks(img: Image.Image, count: int = 90, seed: int = 3) -> Image.Image:
    """沙滩上的碎贝壳/小石子：只加极低对比亮点，不把沙面刷成星空。"""
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer, "RGBA")
    local = random.Random(seed)
    for _ in range(count):
        x = local.randint(0, SIZE - 1)
        y = local.randint(0, SIZE - 1)
        r = local.choice((1, 1, 1, 2, 2, 3))
        draw.ellipse([x - r, y - r, x + r, y + r],
                     fill=(214, 207, 190, local.randint(10, 26)))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def add_island_grass_detail(img: Image.Image) -> Image.Image:
    """海岛草地：压一点亮度，再叠干草黄和裸土暗斑，避免整片纯绿。"""
    img = ImageEnhance.Brightness(img).enhance(0.94)
    img = ImageEnhance.Contrast(img).enhance(1.06)
    # R87 修订：远景坡面是一整块大三角面，细碎草纹完全看不见；
    # 用两级低频噪声铺出干草片/裸土片，保留不规则边缘，避免整片纯绿。
    img = macro_noise(img, 87, (118, 105, 57), 105, 5, 26, 0.38)
    img = macro_noise(img, 88, (20, 29, 16), 80, 7, 30, 0.45)
    return gen.add_grime(img, 0.035, 5, 21)


def add_island_sand_detail(img: Image.Image) -> Image.Image:
    """海岛沙滩：压掉均匀的橄榄色，补风蚀亮斑、湿沙暗斑和碎贝壳。"""
    img = ImageEnhance.Brightness(img).enhance(0.95)
    img = ImageEnhance.Contrast(img).enhance(1.04)
    # 沙地同理会在大块面上摊开，湿沙/干沙的边界要放大才看得见。
    img = macro_noise(img, 81, (208, 199, 172), 85, 5, 24, 0.40)
    img = macro_noise(img, 82, (60, 60, 43), 75, 7, 28, 0.46)
    return add_shell_specks(img, 90, 3)


def add_maze_panel_seams(img: Image.Image) -> Image.Image:
    """迷宫金属墙：横向瓦楞太整齐，补竖向板缝、铆钉和分块明暗。

    贴图仍然 512 循环，但竖向结构会把“一排横线”拆成工业墙板。
    """
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer, "RGBA")
    for i, x in enumerate(range(0, SIZE, 128)):
        if i % 2 == 1:
            draw.rectangle([x, 0, x + 127, SIZE], fill=(12, 14, 16, 9))
        draw.rectangle([x - 1, 0, x + 1, SIZE], fill=(7, 8, 9, 78))
        draw.line([x + 2, 0, x + 2, SIZE], fill=(105, 105, 104, 16))
        for y in (24, SIZE - 26):
            draw.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(154, 150, 138, 34))
            draw.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(12, 13, 14, 110))
    img = Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")
    img = gen.add_rust(img, 9)
    img = gen.add_grime(img, 0.075, 12, 9)
    return img


def add_maze_hazard_wear(img: Image.Image) -> Image.Image:
    """黄黑警示条：补锈斑、脏污和少量斜向划痕，不能还是崭新的印刷条。"""
    img = gen.add_rust(img, 10)
    img = gen.add_grime(img, 0.10, 10, 2)
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer, "RGBA")
    local = random.Random(872)
    for _ in range(26):
        x = local.randint(-20, SIZE)
        y = local.randint(-20, SIZE)
        ln = local.randint(8, 34)
        draw.line([x, y, x + ln, y + ln], fill=(176, 164, 128, local.randint(8, 20)), width=1)
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def make_new_albedo(name: str) -> Image.Image:
    """新补材质的底图，全部从 CC0 照片出发，不凭空画纯色。"""
    if name == "window_glass":
        # 直接复用 R82 的暗蓝窗玻璃，再压暗一点，保持玻璃反射层次
        base = Image.open(R82_PREVIEW / "city_window_glass.png").convert("RGB")
        base = ImageEnhance.Brightness(base).enhance(0.82)
        base = ImageEnhance.Color(base).enhance(0.65)
        return base

    if name.startswith("door_plate_"):
        # 门牌：深青铜底板 + 细边框 + 大号房号，避免 12 张全是同一块纯棕色。
        # R85：数字从 160px 收到 128px，并在四角加黄铜螺钉，近看更像真实门牌，
        # 不再是一块巨大的“01”贴在墙上。
        base = gen.photo_color("Metal032", (58, 66, 64), 0.10, 0.74, 1.04)
        d = ImageDraw.Draw(base)
        d.rectangle([10, 10, SIZE - 11, SIZE - 11], outline=(126, 108, 72), width=4)
        d.rectangle([22, 22, SIZE - 23, SIZE - 23], outline=(32, 34, 32), width=2)
        for cx, cy in ((30, 30), (SIZE - 31, 30), (30, SIZE - 31), (SIZE - 31, SIZE - 31)):
            d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=(150, 122, 74), outline=(38, 34, 28))
            d.line([cx - 3, cy - 1, cx + 3, cy + 1], fill=(92, 72, 44))
        try:
            font = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 128)
        except Exception:
            font = ImageFont.load_default()
        num = name.rsplit("_", 1)[-1]
        box = d.textbbox((0, 0), num, font=font)
        d.text(((SIZE - (box[2] - box[0])) / 2, (SIZE - (box[3] - box[1])) / 2 - 8),
               num, font=font, fill=(190, 172, 126))
        base = gen.add_rust(base, 2)
        base = gen.add_grime(base, 0.06, 6, 9)
        return base

    if name not in NEW_PHOTO:
        raise KeyError(f"没有为新材质 {name} 配置照片来源")

    asset, target, sat, bright, contrast = NEW_PHOTO[name]
    base = gen.photo_color(asset, target, sat, bright, contrast)

    if name == "shopfront":
        # 店面：暗色玻璃 + 竖向金属窗框，避免一整块均匀黑板
        d = ImageDraw.Draw(base)
        for x in range(0, SIZE, 128):
            d.rectangle([x, 0, x + 9, SIZE], fill=(15, 17, 19))
        d.rectangle([0, 0, SIZE, 16], fill=(18, 20, 22))
        d.rectangle([0, SIZE - 18, SIZE, SIZE], fill=(14, 16, 18))
        base = gen.add_grime(base, 0.08, 8, 3)
    elif name == "sidewalk_tile":
        d = ImageDraw.Draw(base)
        for x in range(0, SIZE, 128):
            d.line([(x, 0), (x, SIZE)], fill=(52, 55, 58), width=2)
        for y in range(0, SIZE, 128):
            d.line([(0, y), (SIZE, y)], fill=(52, 55, 58), width=2)
        base = gen.add_cracks(base, 10, 34)
    elif name == "barn_roof":
        base = gen.add_rust(base, 12)
    elif name == "barn_red":
        # 红色谷仓木板：竖向板缝 + 钉子头
        d = ImageDraw.Draw(base)
        for x in range(0, SIZE, 64):
            d.line([(x, 0), (x, SIZE)], fill=(58, 31, 24), width=2)
            for y in range(24, SIZE, 96):
                d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(32, 29, 25))
        base = gen.add_grime(base, 0.10, 10, 5)
    elif name == "barn_door":
        d = ImageDraw.Draw(base)
        for x in range(0, SIZE, 64):
            d.line([(x, 0), (x, SIZE)], fill=(44, 34, 26), width=2)
            for y in range(18, SIZE, 90):
                d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(28, 25, 22))
        base = gen.add_grime(base, 0.12, 10, 8)
    return base


def normal_for(name: str, img: Image.Image) -> Image.Image | None:
    if name == "window_glass":
        return None
    if name.startswith("door_plate_"):
        return gen.height_normal(img, 0.55)
    if name == "barn_door":
        return gen.photo_normal("WoodFloor040", 0.75)
    if name == "barn_red":
        return gen.photo_normal("WoodFloor040", 0.85)
    if name == "barn_roof":
        return gen.photo_normal("CorrugatedSteel009", 1.10)
    if name == "shopfront":
        return gen.photo_normal("Tiles141", 0.65)
    if name == "sidewalk_tile":
        return gen.photo_normal("Concrete034", 0.95)
    # 已有材质沿用 R82 的规则：照片 NormalGL 或从 albedo 推高度
    return gen.normal_for(name, img)[0]


def surface_for(name: str) -> str:
    # R87：城市玻璃立面旧 VMT 误写成 concrete，先按材质名纠正，
    # 避免玻璃被当水泥处理、脚步/弹孔反馈也错。
    if name in {"window_glass", "city_glass", "city_window_glass", "city_facade_glass"}:
        return "glass"
    old = GAME_MAT / f"{name}.vmt"
    if old.exists():
        text = old.read_text(encoding="ascii", errors="ignore")
        import re
        m = re.search(r'"\$surfaceprop"\s+"([^"]+)"', text)
        if m:
            return m.group(1)
    if name in {"shopfront", "barn_roof", "barn_metal", "roof_dark", "maze_wall_metal"}:
        return "metal"
    return "concrete"


def write_vmt(name: str, normal: bool) -> None:
    surface = surface_for(name)
    vmt_type = "UnlitGeneric" if name == "city_window_lit" else "LightmappedGeneric"
    lines = [f'"{vmt_type}"', "{", f'\t"$basetexture" "coord2map/{name}"']
    if normal:
        lines.append(f'\t"$bumpmap" "coord2map/{name}_n"')
    lines.append(f'\t"$surfaceprop" "{surface}"')
    if name in gen.PHONG or name in EXTRA_PHONG:
        exp, boost, tint = EXTRA_PHONG.get(name, gen.PHONG.get(name))
        lines += [
            '\t"$phong" "1"',
            f'\t"$phongexponent" "{exp:g}"',
            f'\t"$phongboost" "{boost:g}"',
            f'\t"$phongtint" "[{tint[0]:g} {tint[1]:g} {tint[2]:g}]"',
            '\t"$phongfresnelranges" "[0.05 0.2 0.5]"',
        ]
    lines += ['\t"%keywords" l4d2', "}", ""]
    (GAME_MAT / f"{name}.vmt").write_text("\n".join(lines), encoding="ascii")


def save_vtf(path: Path, img: Image.Image, fmt, normal: bool = False) -> None:
    vtf = VTF(SIZE, SIZE, version=(7, 4), flags=(VTFFlags.NORMAL | VTFFlags.HINT_DXT5) if normal else VTFFlags.EMPTY,
              fmt=fmt, bump_scale=1.0)
    frame = vtf.get()
    frame.copy_from(img.convert("RGBA").tobytes(), ImageFormats.RGBA8888)
    vtf.compute_mipmaps()
    with path.open("wb") as f:
        vtf.save(f)


def main() -> None:
    names = scan_materials()
    assert len(names) == 59, f"expected 59 materials, got {len(names)}"
    backup_all(names)

    has_normal = 0
    for name in names:
        if (R82_PREVIEW / f"{name}.png").exists():
            img = Image.open(R82_PREVIEW / f"{name}.png").convert("RGB")
            if name in {"city_facade_brick", "city_facade_office"}:
                img = dim_city_pilasters(img)
                if name == "city_facade_office":
                    # R84：白柱在旧 lightmap 下仍被顶到接近纯白，先压 0.45；
                    # R85 用高位十字线确认高楼的亮白竖柱与底部横带都是这块材质，
                    # 0.45 仍被 lightmap 顶白，再降到 0.28，只保留窗洞的深色。
                    img = ImageEnhance.Brightness(img).enhance(0.28)
            elif name == "city_wall_brick":
                # R84：城市外部白砖柱实际绑定的是 city_wall_brick，
                # 旧 lightmap 会把灰砖顶成纯白；从 R82 底图压到 0.50。
                # R85：0.50 在强日照下仍偏亮，再压到 0.42，并补一层很轻的雨痕，
                # 让大面砖墙有竖向脏迹，不再像一整块均匀白板。
                img = ImageEnhance.Brightness(img).enhance(0.42)
                img = ImageEnhance.Contrast(img).enhance(1.04)
                img = gen.add_grime(img, 0.055, 10, 11)
            elif name == "city_facade_concrete":
                # R86：用 BSP 射线 + 换材质实拍确认，楼底那条刺眼白横带
                # 不是 city_facade_office，而是 city_facade_concrete；
                # 旧 lightmap 把中灰混凝土顶成纯白，这里压到 0.46 并补雨痕。
                img = ImageEnhance.Brightness(img).enhance(0.46)
                img = ImageEnhance.Contrast(img).enhance(1.05)
                img = gen.add_grime(img, 0.05, 9, 13)
            elif name == "island_wood":
                img = adjust_island_wood(img)
                img = gen.add_grime(img, 0.05, 7, 4)
            elif name == "island_grass":
                # R87：整片纯绿的草地太平，补干草黄斑和裸土暗斑。
                img = add_island_grass_detail(img)
            elif name == "island_sand":
                # R87：沙滩原本像一块均匀橄榄布，补风蚀亮斑、湿沙暗斑和碎贝壳。
                img = add_island_sand_detail(img)
            elif name == "island_plaster":
                # 海岛白灰墙在强日照下容易糊成一块，压到 0.86 并加雨痕。
                img = ImageEnhance.Brightness(img).enhance(0.86)
                img = gen.add_grime(img, 0.055, 7, 18)
            elif name == "island_concrete":
                img = ImageEnhance.Brightness(img).enhance(0.90)
                img = gen.add_grime(img, 0.05, 7, 19)
            elif name == "wheat_grass":
                # 麦田地表草也压一档，避免从高处看是一片发白的黄绿色。
                img = ImageEnhance.Brightness(img).enhance(0.84)
                img = macro_patches(img, 83, (120, 105, 58), 16, 14, 45, 150, 32)
            elif name == "wheat_soil":
                # 收割后的土面补湿土暗斑，避免整块均匀棕色。
                img = ImageEnhance.Brightness(img).enhance(0.94)
                img = ImageEnhance.Contrast(img).enhance(1.04)
                img = gen.add_grime(img, 0.05, 8, 21)
            elif name == "wheat_stubble":
                img = ImageEnhance.Brightness(img).enhance(0.94)
                img = gen.add_grime(img, 0.03, 5, 22)
            elif name == "wheat_rut":
                img = ImageEnhance.Brightness(img).enhance(0.94)
                img = gen.add_grime(img, 0.035, 6, 23)
            elif name == "barn_weathered":
                # 谷仓旧木板：补一层很轻的雨痕，保持木纹可读。
                img = ImageEnhance.Brightness(img).enhance(0.94)
                img = gen.add_grime(img, 0.055, 8, 24)
            elif name == "barn_metal":
                img = ImageEnhance.Brightness(img).enhance(0.94)
                img = gen.add_rust(img, 8)
                img = gen.add_grime(img, 0.045, 6, 25)
            elif name == "maze_wall_metal":
                # R87：迷宫最大问题是横向瓦楞一整面重复，补竖向板缝和铆钉。
                img = add_maze_panel_seams(img)
            elif name == "maze_hazard":
                img = add_maze_hazard_wear(img)
            elif name == "maze_concrete":
                img = ImageEnhance.Brightness(img).enhance(0.90)
                img = gen.add_cracks(img, 8, 34)
                img = gen.add_grime(img, 0.06, 7, 26)
            elif name == "maze_rock":
                img = ImageEnhance.Brightness(img).enhance(0.94)
                img = gen.add_grime(img, 0.05, 6, 27)
            elif name == "maze_vent":
                img = gen.add_rust(img, 7)
                img = gen.add_grime(img, 0.05, 6, 28)
            elif name == "maze_ceiling":
                img = ImageEnhance.Brightness(img).enhance(0.92)
                img = gen.add_grime(img, 0.06, 5, 29)
            elif name == "maze_floor":
                img = ImageEnhance.Brightness(img).enhance(1.08)
                img = gen.add_grime(img, 0.04, 4, 30)
            elif name == "metro_wall_tile":
                # R87：地铁大面瓷砖偏亮偏干净，压到 0.86 并补墙面污痕。
                img = ImageEnhance.Brightness(img).enhance(0.86)
                img = ImageEnhance.Contrast(img).enhance(1.04)
                img = gen.add_grime(img, 0.06, 5, 31)
            elif name == "metro_plaster":
                img = ImageEnhance.Brightness(img).enhance(0.84)
                img = gen.add_grime(img, 0.06, 5, 32)
            elif name == "metro_floor":
                img = ImageEnhance.Brightness(img).enhance(0.94)
                img = gen.add_cracks(img, 7, 30)
                img = gen.add_grime(img, 0.05, 4, 33)
            elif name == "metro_ceiling":
                img = ImageEnhance.Brightness(img).enhance(0.90)
                img = gen.add_grime(img, 0.09, 3, 34)
            elif name == "metro_facade":
                img = ImageEnhance.Brightness(img).enhance(0.88)
                img = gen.add_grime(img, 0.055, 6, 35)
        else:
            img = make_new_albedo(name)

        nrm = normal_for(name, img)
        save_vtf(GAME_MAT / f"{name}.vtf", img, ImageFormats.DXT1)
        img.save(OUT_PREVIEW / f"{name}.png")
        if nrm is not None:
            save_vtf(GAME_MAT / f"{name}_n.vtf", nrm, ImageFormats.DXT5, normal=True)
            nrm.save(OUT_PREVIEW / f"{name}_n.png")
            has_normal += 1
        write_vmt(name, nrm is not None)
        print(f"{name:22s} base={float(np.asarray(img).mean()):.1f} n={'yes' if nrm else 'no'}", flush=True)

    # 59 张拼图，方便一眼检查有没有花脸
    thumbs = [OUT_PREVIEW / f"{n}.png" for n in names]
    cols, thumb = 7, 190
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * thumb, rows * thumb), (20, 22, 24))
    for i, p in enumerate(thumbs):
        im = Image.open(p).resize((thumb, thumb), Image.Resampling.LANCZOS)
        sheet.paste(im, ((i % cols) * thumb, (i // cols) * thumb))
    sheet.save(OUT_PREVIEW / "_contact_sheet.png")

    meta = {
        "count": len(names),
        "normal_count": has_normal,
        "names": names,
    }
    (ROOT / "reports" / "r83_materials.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"TOTAL {len(names)} materials, {has_normal} normals")
    print("contact:", OUT_PREVIEW / "_contact_sheet.png")


if __name__ == "__main__":
    main()
