# 生成 R81 全材质库：城市、地铁、迷宫、海岛、麦田五套表面。
# 统一输出 512×512 DXT1 VTF + LightmappedGeneric VMT，避免 L4D2 读 RGBA8888 报错。
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
from srctools.vtf import VTF, ImageFormats
from _vtf_preview import load_vtf_image

GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
OUT = GAME / "materials" / "coord2map"
PREVIEW = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r81_materials")
SIZE = 512
rng = np.random.default_rng(20261128)
OUT.mkdir(parents=True, exist_ok=True)
PREVIEW.mkdir(parents=True, exist_ok=True)


def noise(scale: float, amp: float, size: int = SIZE) -> np.ndarray:
    """低频斑块，范围约 [-amp, amp]。"""
    raw = rng.normal(0, 1, (size, size)).astype(np.float32)
    img = Image.fromarray(((raw - raw.min()) / max(1, raw.max() - raw.min()) * 255).astype(np.uint8))
    arr = np.array(img.filter(ImageFilter.GaussianBlur(scale)), dtype=np.float32)
    arr = (arr - arr.mean()) / max(1, arr.std())
    return arr * amp


def fine(amp: float, size: int = SIZE) -> np.ndarray:
    return rng.normal(0, amp, (size, size)).astype(np.float32)


def rgb(base: tuple[int, int, int], low_amp=4, fine_amp=2) -> Image.Image:
    arr = np.zeros((SIZE, SIZE, 3), dtype=np.float32)
    for i, c in enumerate(base):
        arr[:, :, i] = c + noise(24, low_amp) + fine(fine_amp)
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")


def flatten(img: Image.Image, base: tuple[int, int, int]) -> Image.Image:
    """PIL 直接画 RGBA 时 alpha 不会自动混合；这里按 alpha 把图层压回底色。"""
    arr = np.array(img.convert("RGBA"), dtype=np.float32)
    alpha = arr[:, :, 3:4] / 255.0
    base_arr = np.array(base, dtype=np.float32)
    out = arr[:, :, :3] * alpha + base_arr * (1.0 - alpha)
    return Image.fromarray(out.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")


def save(name: str, img: Image.Image, surface: str, base: tuple[int, int, int], vmt_type="LightmappedGeneric") -> None:
    img = flatten(img, base)
    vtf = VTF(SIZE, SIZE, version=(7, 4), fmt=ImageFormats.DXT1)
    frame = vtf.get()
    frame.copy_from(img.tobytes(), ImageFormats.RGBA8888)
    vtf.compute_mipmaps()
    with (OUT / f"{name}.vtf").open("wb") as f:
        vtf.save(f)
    (OUT / f"{name}.vmt").write_text(
        f'"{vmt_type}"\n{{\n'
        f'\t"$basetexture" "coord2map/{name}"\n'
        f'\t"$surfaceprop" "{surface}"\n'
        '\t"%keywords" l4d2\n'
        '}\n', encoding="ascii")
    img.convert("RGB").save(PREVIEW / f"{name}.png")
    print(f"{name:24s} {surface:8s} {(OUT / (name + '.vtf')).stat().st_size}")


def brick_wall(name: str, base: tuple[int, int, int], mortar: tuple[int, int, int], course=64, width=128) -> None:
    """冷灰砖墙：错缝砖 + 深色灰缝 + 雨水痕。"""
    img = rgb(base, 3, 1.5)
    draw = ImageDraw.Draw(img, "RGBA")
    for y in range(0, SIZE, course):
        draw.line([(0, y), (SIZE, y)], fill=(*mortar, 255), width=3)
        offset = (y // course % 2) * (width // 2)
        for x in range(-offset, SIZE, width):
            draw.line([(x, y), (x, y + course)], fill=(*mortar, 230), width=2)
    # 少量砖面深浅差异
    for _ in range(260):
        x = int(rng.integers(0, SIZE)); y = int(rng.integers(0, SIZE))
        r = int(rng.integers(3, 12))
        shade = int(rng.integers(-12, 16))
        draw.rectangle([x, y, x + r, y + int(r * 0.6)],
                       fill=(max(0, base[0] + shade), max(0, base[1] + shade), max(0, base[2] + shade + 2), 28))
    # 竖向雨痕
    for _ in range(18):
        x = int(rng.integers(0, SIZE))
        w = int(rng.integers(2, 9))
        draw.rectangle([x, 0, x + w, SIZE], fill=(30, 34, 38, 12))
    img = img.filter(ImageFilter.GaussianBlur(0.35))
    save(name, img, "concrete", base)


def panel_wall(name: str, base: tuple[int, int, int], surface="concrete", panel=170, joint=(62, 68, 74)) -> None:
    """大板混凝土/金属幕墙：横向大板 + 细缝 + 污渍。"""
    img = rgb(base, 4, 2)
    draw = ImageDraw.Draw(img, "RGBA")
    for y in range(0, SIZE, panel):
        draw.line([(0, y), (SIZE, y)], fill=(*joint, 255), width=3)
        draw.line([(0, y + 2), (SIZE, y + 2)], fill=(220, 224, 228, 22), width=1)
    for x in range(0, SIZE, panel):
        draw.line([(x, 0), (x, SIZE)], fill=(*joint, 150), width=2)
    for _ in range(40):
        x = int(rng.integers(0, SIZE)); y = int(rng.integers(0, SIZE))
        w = int(rng.integers(20, 90)); h = int(rng.integers(6, 40))
        draw.ellipse([x, y, x + w, y + h], fill=(20, 24, 28, 12))
    save(name, img.filter(ImageFilter.GaussianBlur(0.4)), surface, base)


def sidewalk(name: str, base: tuple[int, int, int], slab=128, surface="concrete") -> None:
    """水泥方砖人行道：方缝 + 细骨料 + 轻微沉降。"""
    img = rgb(base, 4, 3)
    draw = ImageDraw.Draw(img, "RGBA")
    for y in range(0, SIZE, slab):
        draw.line([(0, y), (SIZE, y)], fill=(62, 66, 72, 255), width=3)
    for x in range(0, SIZE, slab):
        draw.line([(x, 0), (x, SIZE)], fill=(62, 66, 72, 255), width=3)
    for _ in range(900):
        x = int(rng.integers(0, SIZE)); y = int(rng.integers(0, SIZE))
        c = int(rng.integers(60, 105))
        draw.point((x, y), fill=(c, c, c + 2, 80))
    for _ in range(24):
        x = int(rng.integers(0, SIZE)); y = int(rng.integers(0, SIZE))
        w = int(rng.integers(20, 70)); h = int(rng.integers(10, 40))
        draw.ellipse([x, y, x + w, y + h], fill=(40, 44, 48, 16))
    save(name, img.filter(ImageFilter.GaussianBlur(0.35)), surface, base)


def corrugated(name: str, base: tuple[int, int, int], surface="metal", stripe=16, rust=True) -> None:
    """竖条波纹金属：高光/阴影条 + 铆钉 + 锈迹。"""
    img = rgb(base, 3, 2)
    draw = ImageDraw.Draw(img, "RGBA")
    for x in range(0, SIZE, stripe):
        draw.rectangle([x, 0, x + stripe // 2, SIZE], fill=(255, 255, 255, 16))
        draw.line([(x, 0), (x, SIZE)], fill=(18, 20, 24, 120), width=1)
    # 铆钉
    for y in range(24, SIZE, 96):
        for x in range(8, SIZE, stripe * 2):
            draw.ellipse([x, y, x + 3, y + 3], fill=(150, 156, 164, 90))
    if rust:
        for _ in range(30):
            x = int(rng.integers(0, SIZE)); y = int(rng.integers(0, SIZE))
            r = int(rng.integers(6, 34))
            draw.ellipse([x, y, x + r, y + int(r * 0.6)], fill=(110, 56, 30, 26))
            draw.line([(x + r // 2, y), (x + r // 2, y + int(r * 2)), (x, y + int(r * 3))],
                      fill=(92, 44, 24, 20), width=1)
    save(name, img.filter(ImageFilter.GaussianBlur(0.35)), surface, base)


def metal_plate(name: str, base: tuple[int, int, int], surface="metal") -> None:
    img = rgb(base, 2, 2)
    draw = ImageDraw.Draw(img, "RGBA")
    for x in range(0, SIZE, 128):
        draw.line([(x, 0), (x, SIZE)], fill=(22, 24, 28, 160), width=2)
    for y in range(0, SIZE, 128):
        draw.line([(0, y), (SIZE, y)], fill=(22, 24, 28, 140), width=2)
    for _ in range(120):
        x = int(rng.integers(0, SIZE)); y = int(rng.integers(0, SIZE))
        draw.point((x, y), fill=(170, 175, 182, 60))
    save(name, img.filter(ImageFilter.GaussianBlur(0.3)), surface, base)


def tile(name: str, base: tuple[int, int, int], grout: tuple[int, int, int], tile_size=64, surface="concrete") -> None:
    """地铁/公共空间瓷砖：小方砖 + 脏缝 + 局部破损。"""
    img = rgb(base, 3, 2)
    draw = ImageDraw.Draw(img, "RGBA")
    for y in range(0, SIZE, tile_size):
        draw.line([(0, y), (SIZE, y)], fill=(*grout, 230), width=2)
    for x in range(0, SIZE, tile_size):
        draw.line([(x, 0), (x, SIZE)], fill=(*grout, 230), width=2)
    for _ in range(40):
        x = int(rng.integers(0, SIZE)); y = int(rng.integers(0, SIZE))
        draw.rectangle([x, y, x + int(rng.integers(8, 26)), y + int(rng.integers(8, 26))],
                       fill=(24, 28, 30, 20))
    for _ in range(30):
        x = int(rng.integers(0, SIZE)); y = int(rng.integers(0, SIZE))
        draw.line([(x, y), (x + int(rng.integers(-12, 12)), y + int(rng.integers(10, 40)))],
                  fill=(20, 24, 26, 22), width=1)
    save(name, img.filter(ImageFilter.GaussianBlur(0.3)), surface, base)


def hazard(name: str) -> None:
    """旧工业警示条：暗黄/黑斜纹，不要荧光黄。"""
    img = rgb((52, 52, 48), 2, 1)
    draw = ImageDraw.Draw(img, "RGBA")
    step = 72
    for k in range(-SIZE, SIZE * 2, step):
        draw.polygon([(k, 0), (k + step // 2, 0), (k + step // 2 + SIZE, SIZE), (k + SIZE, SIZE)],
                     fill=(156, 128, 52, 235))
        draw.polygon([(k + step // 2, 0), (k + step, 0), (k + step + SIZE, SIZE), (k + step // 2 + SIZE, SIZE)],
                     fill=(24, 24, 22, 235))
    for _ in range(80):
        x = int(rng.integers(0, SIZE)); y = int(rng.integers(0, SIZE))
        draw.ellipse([x, y, x + int(rng.integers(2, 10)), y + int(rng.integers(2, 10))],
                     fill=(40, 36, 28, 60))
    save(name, img.filter(ImageFilter.GaussianBlur(0.5)), "metal", (52, 52, 48))


def vent(name: str) -> None:
    img = rgb((42, 45, 49), 2, 1)
    draw = ImageDraw.Draw(img, "RGBA")
    for x in range(0, SIZE, 28):
        draw.rectangle([x, 0, x + 20, SIZE], fill=(16, 18, 20, 235))
        draw.line([(x + 21, 0), (x + 21, SIZE)], fill=(130, 136, 142, 35), width=1)
    save(name, img.filter(ImageFilter.GaussianBlur(0.3)), "metal", (42, 45, 49))


def rock(name: str) -> None:
    img = rgb((48, 50, 52), 8, 3)
    draw = ImageDraw.Draw(img, "RGBA")
    for _ in range(50):
        x = int(rng.integers(0, SIZE)); y = int(rng.integers(0, SIZE))
        pts = [(x, y)]
        for _ in range(4):
            x += int(rng.integers(-40, 41)); y += int(rng.integers(-40, 41))
            pts.append((x, y))
        draw.line(pts, fill=(14, 16, 18, 100), width=1)
    for _ in range(40):
        x = int(rng.integers(0, SIZE)); y = int(rng.integers(0, SIZE))
        draw.ellipse([x, y, x + int(rng.integers(10, 50)), y + int(rng.integers(8, 28))],
                     fill=(70, 72, 74, 24))
    save(name, img.filter(ImageFilter.GaussianBlur(0.5)), "rock", (48, 50, 52))


def sand(name: str) -> None:
    img = rgb((150, 136, 105), 4, 5)
    draw = ImageDraw.Draw(img, "RGBA")
    for _ in range(70):
        y = int(rng.integers(0, SIZE))
        pts = [(0, y)]
        for x in range(0, SIZE, 32):
            pts.append((x, y + int(math.sin(x / 32 + rng.normal(0, 0.8)) * 4)))
        draw.line(pts, fill=(115, 102, 78, 18), width=1)
    for _ in range(600):
        x = int(rng.integers(0, SIZE)); y = int(rng.integers(0, SIZE))
        c = int(rng.integers(80, 150))
        draw.point((x, y), fill=(c, c - 8, c - 20, 60))
    save(name, img.filter(ImageFilter.GaussianBlur(0.3)), "sand", (150, 136, 105))


def grass(name: str, base=(74, 92, 56)) -> None:
    img = rgb(base, 6, 4)
    draw = ImageDraw.Draw(img, "RGBA")
    for _ in range(1000):
        x = int(rng.integers(0, SIZE)); y = int(rng.integers(0, SIZE))
        h = int(rng.integers(5, 18))
        c = int(rng.integers(55, 105))
        draw.line([(x, y), (x + int(rng.integers(-5, 6)), y - h)],
                  fill=(c - 20, c, c - 30, 100), width=1)
    for _ in range(26):
        x = int(rng.integers(0, SIZE)); y = int(rng.integers(0, SIZE))
        draw.ellipse([x, y, x + int(rng.integers(20, 80)), y + int(rng.integers(10, 40))],
                     fill=(30, 36, 24, 18))
    save(name, img.filter(ImageFilter.GaussianBlur(0.35)), "grass", base)


def soil(name: str, base=(74, 62, 46), furrow=True) -> None:
    img = rgb(base, 5, 3)
    draw = ImageDraw.Draw(img, "RGBA")
    if furrow:
        for y in range(0, SIZE, 48):
            draw.line([(0, y), (SIZE, y)], fill=(38, 30, 22, 120), width=3)
            draw.line([(0, y + 4), (SIZE, y + 4)], fill=(120, 104, 78, 26), width=1)
    for _ in range(260):
        x = int(rng.integers(0, SIZE)); y = int(rng.integers(0, SIZE))
        draw.ellipse([x, y, x + int(rng.integers(2, 9)), y + int(rng.integers(2, 7))],
                     fill=(32, 26, 20, 50))
    save(name, img.filter(ImageFilter.GaussianBlur(0.35)), "dirt", base)


def stubble(name: str) -> None:
    img = rgb((86, 70, 44), 3, 3)
    draw = ImageDraw.Draw(img, "RGBA")
    for _ in range(2500):
        x = int(rng.integers(0, SIZE)); y = int(rng.integers(0, SIZE))
        h = int(rng.integers(10, 34))
        c = int(rng.integers(140, 196))
        draw.line([(x, y), (x + int(rng.integers(-3, 4)), y - h)],
                  fill=(c, c - 24, c - 58, 180), width=1)
    for _ in range(20):
        x = int(rng.integers(0, SIZE)); y = int(rng.integers(0, SIZE))
        draw.ellipse([x, y, x + int(rng.integers(30, 100)), y + int(rng.integers(10, 40))],
                     fill=(40, 30, 16, 20))
    save(name, img.filter(ImageFilter.GaussianBlur(0.25)), "grass", (86, 70, 44))


def wood(name: str, base=(92, 72, 52), vertical=True, surface="wood") -> None:
    img = rgb(base, 4, 2)
    draw = ImageDraw.Draw(img, "RGBA")
    step = 42
    if vertical:
        for x in range(0, SIZE, step):
            draw.line([(x, 0), (x, SIZE)], fill=(42, 30, 20, 140), width=2)
            for _ in range(4):
                y0 = int(rng.integers(0, SIZE))
                draw.line([(x + 2, y0), (x + 2, y0 + int(rng.integers(40, 140))),
                          (x + step - 3, y0 + int(rng.integers(-20, 20)))],
                          fill=(50, 36, 24, 26), width=1)
    else:
        for y in range(0, SIZE, step):
            draw.line([(0, y), (SIZE, y)], fill=(42, 30, 20, 140), width=2)
    save(name, img.filter(ImageFilter.GaussianBlur(0.3)), surface, base)


def glass(name: str) -> None:
    """城市玻璃幕墙：深蓝灰底 + 细窗框 + 少量反光，不做镜面白板。"""
    base = (34, 44, 54)
    img = rgb(base, 3, 2)
    draw = ImageDraw.Draw(img, "RGBA")
    for x in range(0, SIZE, 96):
        draw.line([(x, 0), (x, SIZE)], fill=(18, 22, 26, 220), width=3)
    for y in range(0, SIZE, 128):
        draw.line([(0, y), (SIZE, y)], fill=(18, 22, 26, 200), width=2)
    for _ in range(24):
        x = int(rng.integers(0, SIZE)); y = int(rng.integers(0, SIZE))
        draw.line([(x, y), (x + int(rng.integers(30, 90)), y + int(rng.integers(10, 40)))],
                  fill=(120, 138, 150, 18), width=1)
    save(name, img.filter(ImageFilter.GaussianBlur(0.3)), "glass", base)


def window_glass(name: str) -> None:
    """暗窗玻璃：低反射深蓝底 + 窗框，避免夜间被灯光刷成青白板。"""
    base = (18, 24, 30)
    img = rgb(base, 2, 1)
    draw = ImageDraw.Draw(img, "RGBA")
    for x in range(0, SIZE, 128):
        draw.line([(x, 0), (x, SIZE)], fill=(7, 9, 12, 240), width=4)
    for y in range(0, SIZE, 128):
        draw.line([(0, y), (SIZE, y)], fill=(7, 9, 12, 220), width=3)
    for _ in range(16):
        x = int(rng.integers(0, SIZE)); y = int(rng.integers(0, SIZE))
        draw.line([(x, y), (x + int(rng.integers(20, 60)), y + int(rng.integers(6, 20)))],
                  fill=(52, 66, 78, 22), width=1)
    save(name, img.filter(ImageFilter.GaussianBlur(0.3)), "glass", base)


def window_lit(name: str) -> None:
    """夜景亮窗：暗窗框 + 稀疏暖黄窗格，用 UnlitGeneric，避免旧图整片青白发光。"""
    base = (16, 18, 22)
    img = rgb(base, 2, 1)
    draw = ImageDraw.Draw(img, "RGBA")
    for x in range(0, SIZE, 64):
        draw.line([(x, 0), (x, SIZE)], fill=(5, 6, 8, 255), width=3)
    for y in range(0, SIZE, 96):
        draw.line([(0, y), (SIZE, y)], fill=(5, 6, 8, 255), width=3)
    for y in range(0, SIZE, 96):
        for x in range(0, SIZE, 64):
            lit = int(rng.integers(0, 4))
            if lit == 0:
                continue
            shade = int(rng.integers(0, 3))
            warm = [(146, 116, 74), (112, 90, 60), (84, 70, 52)][shade]
            draw.rectangle([x + 8, y + 10, x + 58, y + 84], fill=(*warm, 255))
            draw.line([(x + 32, y + 10), (x + 32, y + 84)], fill=(30, 24, 18, 180), width=2)
    save(name, img.filter(ImageFilter.GaussianBlur(0.25)), "glass", base, vmt_type="UnlitGeneric")


def recolor_facade(name: str, src: str, color=0.45, bright=0.82, tint=None, tint_amt=0.0,
                   high_thresh=0.0, high_scale=1.0) -> None:
    """把旧夜景立面的红白高对比配色压成旧城灰砖/灰幕墙，保留窗洞布局。

    旧 facade_brick_night 是红砖+奶油白柱+黑窗；直接重画会改变窗洞对位，
    这里只做降饱和/压暗，并把高亮奶油白柱单独压到中灰，避免白板抢眼。
    """
    raw = (OUT / f"{src}.vtf").read_bytes()
    img, _info = load_vtf_image(raw)
    img = ImageEnhance.Color(img.convert("RGB")).enhance(color)
    img = ImageEnhance.Brightness(img).enhance(bright)
    arr = np.array(img, dtype=np.float32)
    if high_thresh > 0 and high_scale < 1.0:
        lum = arr.mean(axis=2)
        arr[lum > high_thresh] *= high_scale
    if tint is not None:
        arr = arr * (1.0 - tint_amt) + np.array(tint, dtype=np.float32) * tint_amt
    img = Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGB")
    save(name, img.convert("RGBA"), "concrete", (96, 92, 86))


def crosswalk(name: str) -> None:
    """旧路口横道：旧沥青底 + 两条磨旧浅灰条，避免纯白发光。"""
    base = (58, 58, 60)
    img = rgb(base, 3, 2)
    draw = ImageDraw.Draw(img, "RGBA")
    for y in range(20, SIZE, 112):
        draw.rectangle([0, y, SIZE, y + 34], fill=(150, 148, 138, 232))
        draw.rectangle([0, y + 34, SIZE, y + 38], fill=(92, 90, 84, 210))
    for _ in range(120):
        x = int(rng.integers(0, SIZE)); y = int(rng.integers(0, SIZE))
        draw.line([(x, y), (x + int(rng.integers(4, 22)), y + int(rng.integers(-2, 3)))],
                  fill=(20, 20, 22, 70), width=1)
    save(name, img.filter(ImageFilter.GaussianBlur(0.3)), "concrete", base)


def lane_mark(name: str) -> None:
    """车道线：暗沥青底 + 一条磨旧灰白线，不要荧光白。"""
    base = (56, 56, 58)
    img = rgb(base, 3, 2)
    draw = ImageDraw.Draw(img, "RGBA")
    draw.rectangle([0, 224, SIZE, 286], fill=(158, 154, 142, 235))
    for _ in range(60):
        x = int(rng.integers(0, SIZE)); y = int(rng.integers(224, 286))
        draw.point((x, y), fill=(70, 68, 62, 120))
    save(name, img.filter(ImageFilter.GaussianBlur(0.3)), "concrete", base)


def main() -> None:
    # 城市：整体再压暗一档，避免旧图奶油白墙+白横道过曝
    brick_wall("city_wall_brick", (104, 106, 108), (58, 60, 62))
    panel_wall("city_facade_concrete", (86, 90, 94))
    sidewalk("city_sidewalk", (78, 80, 82))
    corrugated("city_metal", (68, 74, 82))
    soil("city_ground", (62, 62, 60), furrow=False)
    recolor_facade("city_facade_brick", "facade_brick_night", 0.45, 0.84,
                   (104, 100, 92), 0.08, 145, 0.60)
    recolor_facade("city_facade_office", "facade_office_night", 0.50, 0.78, (92, 100, 110), 0.10)
    recolor_facade("city_facade_glass", "facade_glass_night", 0.35, 0.74, (38, 52, 64), 0.18)
    crosswalk("city_crosswalk")
    lane_mark("city_lane_mark")
    glass("city_glass")
    window_glass("city_window_glass")
    window_lit("city_window_lit")

    # 地铁
    tile("metro_wall_tile", (104, 110, 114), (62, 68, 72), 64)
    panel_wall("metro_facade", (94, 98, 102), panel=128, joint=(58, 62, 66))
    panel_wall("metro_plaster", (106, 102, 96), panel=220, joint=(74, 70, 64))
    tile("metro_floor", (72, 76, 78), (34, 38, 40), 128, "concrete")
    metal_plate("metro_ceiling", (82, 86, 90))

    # 迷宫
    corrugated("maze_wall_metal", (56, 60, 66))
    hazard("maze_hazard")
    vent("maze_vent")
    rock("maze_rock")
    brick_wall("maze_concrete", (78, 82, 84), (40, 44, 46), 96, 160)
    metal_plate("maze_floor", (38, 41, 44))
    metal_plate("maze_ceiling", (54, 58, 62))

    # 海岛
    sand("island_sand")
    grass("island_grass", (72, 92, 52))
    sidewalk("island_concrete", (98, 98, 94), 180)
    wood("island_wood", (82, 60, 40))
    corrugated("island_metal", (72, 76, 80))
    panel_wall("island_plaster", (112, 108, 98), panel=220, joint=(82, 78, 70))

    # 麦田
    soil("wheat_soil", (72, 59, 42))
    stubble("wheat_stubble")
    grass("wheat_grass", (96, 100, 62))
    soil("wheat_road", (66, 56, 44), furrow=False)
    soil("wheat_rut", (52, 46, 38), furrow=False)
    wood("barn_weathered", (96, 86, 72), vertical=True)
    corrugated("barn_metal", (92, 62, 46), surface="metal")
    wood("barn_wood", (70, 54, 38), vertical=True)
    metal_plate("wheat_roof", (46, 46, 44))
    brick_wall("wheat_brick", (94, 76, 66), (58, 50, 44), 32, 64)

    # 通用屋顶
    metal_plate("roof_dark", (44, 46, 48))

    # 材质预览拼图
    files = [f for f in sorted(PREVIEW.glob("*.png")) if f.name != "_contact_sheet.png"]
    cols = 6
    thumb = 220
    rows = math.ceil(len(files) / cols)
    sheet = Image.new("RGB", (cols * thumb, rows * thumb), (20, 22, 24))
    for i, f in enumerate(files):
        im = Image.open(f).resize((thumb, thumb))
        sheet.paste(im, ((i % cols) * thumb, (i // cols) * thumb))
    sheet.save(PREVIEW / "_contact_sheet.png")
    print("contact sheet:", PREVIEW / "_contact_sheet.png")


if __name__ == "__main__":
    main()
