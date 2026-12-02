"""生成三套主题天空盒：城市黄昏、海岛晴空、农场破晓。

设计原则：
- 整圈 4096 宽全景一次画完，再按 ft/lf/bk/rt 裁成 1024×512 四面，跨面不会出现 V 形缺口。
- 只用程序化渐变 + 剪影 + 柔化云层，不依赖第三方贴图，避免版权和压缩块。
- 写 BGRA8888 VTF + UnlitGeneric VMT，沿用 v80o 已验证的天空盒写法。
"""
from io import BytesIO
from pathlib import Path
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from srctools.vtf import VTF, ImageFormats, VTFFlags

OUT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\_theme_sky_assets\materials\skybox")
PREVIEW = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\theme_sky_preview")
OUT.mkdir(parents=True, exist_ok=True)
PREVIEW.mkdir(parents=True, exist_ok=True)

W, H = 1024, 512
PANO = W * 4
UP = 512
FACE_ORDER = {"ft": 0, "lf": 1, "bk": 2, "rt": 3}

VMT = """UnlitGeneric
{{
    $basetexture "skybox/{name}"
    $color2 "[{color}]"
    $nofog 1
    $ignorez 1
}}
"""


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def vertical_base(w, h, top, mid, bottom, horizon=0.22):
    """竖直渐变：图像上方是地平线、下方是天顶。

    实机截图验证：贴图顶边对应地平线，底边对应天顶。参数顺序因此是
    top=地平线色，mid=中空色，bottom=天顶色。
    """
    img = Image.new("RGBA", (w, h))
    p = img.load()
    edge = max(0.02, horizon)
    for y in range(h):
        t = y / max(1, h - 1)
        if t < edge:
            c = lerp(top, mid, t / edge)
        else:
            c = lerp(mid, bottom, (t - edge) / max(0.01, 1.0 - edge))
        for x in range(w):
            p[x, y] = (c[0], c[1], c[2], 255)
    return img


def draw_clouds(img, seed, bands, color, alpha=120, blur=18):
    """用低透明度椭圆叠出云带；最后仍是不透明底，不会透黑洞。"""
    rng = random.Random(seed)
    w, h = img.size
    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    for cy_frac, count, width_frac, strength in bands:
        for _ in range(count):
            cx = int(w * rng.uniform(-0.05, 1.05))
            cy = int(h * (cy_frac + rng.uniform(-0.04, 0.04)))
            rx = int(w * rng.uniform(*width_frac))
            ry = int(h * rng.uniform(0.012, 0.035))
            md.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=strength)
    mask = mask.filter(ImageFilter.GaussianBlur(blur))
    mask = mask.point(lambda v: min(alpha, int(v * 0.75)))
    cloud = Image.new("RGBA", (w, h), (*color, 255))
    img.alpha_composite(Image.composite(cloud, Image.new("RGBA", (w, h), (0, 0, 0, 0)), mask))


def draw_cumulus(img, seed, count=12, y0=0.18, y1=0.62, scale=(28, 85), alpha=205):
    """成团积云：多个椭圆叠出蓬松轮廓，再整体柔化。

    每个云团由 10~16 个互相重叠的小椭圆组成，避免小尺度下变成孤立灰块；
    云底只压很淡的冷灰，保持亮白体积。
    """
    rng = random.Random(seed)
    w, h = img.size
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(count):
        cx = rng.randint(int(w * 0.02), int(w * 0.98))
        cy = int(h * rng.uniform(y0, y1))
        base = rng.randint(*scale)
        puffs = rng.randint(10, 16)
        for _ in range(puffs):
            dx = rng.randint(-base, base)
            dy = rng.randint(-base // 2, base // 2)
            rx = rng.randint(max(6, base // 2), max(8, base))
            ry = rng.randint(max(4, base // 4), max(6, base // 2))
            d.ellipse((cx + dx - rx, cy + dy - ry, cx + dx + rx, cy + dy + ry),
                      fill=(246, 249, 252, alpha))
        # 云底压一层很淡的冷灰，避免整团死白
        d.ellipse((cx - base, cy + base // 3, cx + base, cy + base // 2),
                  fill=(168, 184, 200, 55))
    layer = layer.filter(ImageFilter.GaussianBlur(3))
    img.alpha_composite(layer)


def draw_sun(img, u, v, color=(255, 196, 138), radius=24):
    """低对比日轮：中间亮、边缘柔，不画实心白饼。"""
    w, h = img.size
    cx, cy = int(w * u), int(h * v)
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for grx, gry, a in ((radius * 5, radius * 4, 8), (radius * 3, radius * 2.4, 18),
                        (radius * 1.8, radius * 1.4, 34), (radius, radius * 0.8, 60)):
        gd.ellipse((cx - grx, cy - gry, cx + grx, cy + gry), fill=(*color, a))
    glow = glow.filter(ImageFilter.GaussianBlur(16))
    img.alpha_composite(glow)
    d = ImageDraw.Draw(img)
    for i in range(8, 0, -1):
        t = i / 8
        c = lerp(color, (255, 245, 220), 1 - t)
        d.ellipse((cx - radius * t, cy - radius * 0.8 * t,
                   cx + radius * t, cy + radius * 0.8 * t), fill=(*c, 255))


def fill_shape(img, pts, top_color, bottom_color):
    """多边形剪影 + 从上到下的渐变，避免纯色剪纸。"""
    w, h = img.size
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    grad = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gp = grad.load()
    for y in range(h):
        t = y / max(1, h - 1)
        c = tuple(int(top_color[i] * (1 - t) + bottom_color[i] * t) for i in range(3))
        for x in range(w):
            gp[x, y] = (*c, 255)
    img.paste(grad, (0, 0), mask)


def city_scene(img, seed):
    """城市黄昏：两层楼群剪影 + 零星暖窗 + 低日轮。"""
    rng = random.Random(seed)
    w, h = img.size
    # 后层：更矮、更冷，给天际线留出层次；高度控制在画面下缘 15~30%，
    # 否则 Source 天空面的垂直拉伸会把楼群推到天顶，形成突兀的大黑块。
    for layer, (base_h, color) in enumerate((
        (105, (48, 56, 76)),
        (160, (20, 24, 38)),
    )):
        x = -30
        while x < w:
            bw = rng.randint(26, 72)
            bh = rng.randint(int(base_h * 0.55), base_h)
            inset = rng.randint(2, 7)
            pts = [(x, 0), (x, bh - inset), (x + bw * 0.18, bh),
                   (x + bw - inset, bh - rng.randint(0, 5)), (x + bw, 0)]
            fill_shape(img, pts, color, (8, 10, 18))
            if layer == 1 and bh > 85:
                for _ in range(rng.randint(2, 6)):
                    wx = x + rng.randint(4, max(5, bw - 8))
                    wy = rng.randint(10, max(11, bh - 12))
                    ww = rng.randint(2, 3)
                    wh = rng.randint(3, 6)
                    ImageDraw.Draw(img).rectangle((wx, wy, wx + ww, wy + wh),
                                                  fill=(255, 186, 104, 255))
            x += bw + rng.randint(2, 8)
    draw_clouds(img, seed + 9,
                ((0.34, 8, (0.06, 0.18), 26), (0.46, 6, (0.10, 0.25), 18)),
                (112, 112, 128), alpha=90, blur=22)
    draw_sun(img, 0.55, 0.32, (255, 178, 118), 26)
    # 地平线附近一条很淡的雾带，压住楼群根部
    haze = Image.new("RGBA", img.size, (0, 0, 0, 0))
    hd = ImageDraw.Draw(haze)
    hd.rectangle((0, 0, w, int(h * 0.14)), fill=(190, 174, 166, 40))
    haze = haze.filter(ImageFilter.GaussianBlur(24))
    img.alpha_composite(haze)


def island_scene(img, seed):
    """海岛晴空：高饱和蓝 + 积云 + 远处低矮海岛。"""
    rng = random.Random(seed)
    w, h = img.size
    # 海岛天空保持干净，只用极淡的高空云带，避免小尺度云团变成灰色石块
    draw_clouds(img, seed + 3,
                ((0.10, 7, (0.14, 0.32), 14), (0.20, 6, (0.12, 0.28), 10)),
                (238, 246, 252), alpha=58, blur=30)
    draw_clouds(img, seed + 13,
                ((0.30, 8, (0.08, 0.22), 28),),
                (226, 236, 246), alpha=80, blur=18)
    # 远处海岛剪影：低矮、偏青黑，给海平线一点内容
    for _ in range(11):
        cx = rng.randint(-100, w + 100)
        iw = rng.randint(120, 340)
        ih = rng.randint(26, 85)
        pts = [(cx, 0), (cx + iw * 0.10, ih * 0.55),
               (cx + iw * 0.28, ih), (cx + iw * 0.55, ih * 0.82),
               (cx + iw * 0.78, ih * 0.42), (cx + iw, 0)]
        fill_shape(img, pts, (34, 62, 68), (12, 26, 34))
    # 海面反光：只在地平线附近薄薄一条
    glint = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glint)
    for _ in range(24):
        gx = rng.randint(0, w)
        gy = int(h * rng.uniform(0.0, 0.08))
        gd.ellipse((gx, gy, gx + rng.randint(6, 24), gy + 1),
                   fill=(220, 240, 250, rng.randint(30, 80)))
    glint = glint.filter(ImageFilter.GaussianBlur(2))
    img.alpha_composite(glint)


def wheat_night_scene(img, seed):
    """麦田夜幕：深蓝夜空 + 星点 + 冷月 + 农场树线/水塔剪影 + 零星暖窗。"""
    rng = random.Random(seed)
    w, h = img.size
    # 星点：只落在中高空，避免地平线附近太密
    sd = ImageDraw.Draw(img)
    for _ in range(260):
        sx = rng.randint(0, w - 1)
        sy = int(h * rng.uniform(0.30, 0.92))
        a = rng.randint(40, 150)
        r = rng.choice((0, 0, 0, 1))
        sd.ellipse((sx - r, sy - r, sx + r, sy + r), fill=(210, 222, 245, a))
    # 冷月：月盘 + 多层柔光
    draw_sun(img, 0.62, 0.48, (196, 214, 240), 17)
    # 细长夜云，压得很淡
    draw_clouds(img, seed + 5,
                ((0.22, 8, (0.10, 0.26), 20), (0.38, 6, (0.12, 0.30), 14)),
                (86, 92, 112), alpha=55, blur=26)
    # 远树线
    yy = []
    for x in range(w):
        u = x / w * 2 * math.pi
        yy.append(52
                  + 15 * math.sin(3 * u + 0.8)
                  + 8 * math.sin(11 * u + 2.1)
                  + 3 * math.sin(29 * u + 0.4))
    pts = [(0, 0)] + [(x, int(yy[x])) for x in range(w)] + [(w - 1, 0)]
    fill_shape(img, pts, (22, 26, 30), (6, 8, 12))
    # 高树
    for _ in range(20):
        cx = rng.randint(0, w)
        th = rng.randint(38, 92)
        tw = rng.randint(4, 8)
        ImageDraw.Draw(img).polygon([(cx - tw, 0), (cx, th), (cx + tw, 0)],
                                    fill=(12, 16, 20, 255))
    # 水塔 / 谷仓剪影 + 暖窗
    for cx, height, width in ((int(w * 0.18), 120, 46), (int(w * 0.72), 170, 60)):
        d = ImageDraw.Draw(img)
        d.rectangle((cx - width // 2, 0, cx + width // 2, height),
                    fill=(20, 20, 22, 255))
        d.polygon([(cx - width // 2 - 6, height),
                   (cx, height + 26),
                   (cx + width // 2 + 6, height)],
                  fill=(16, 16, 18, 255))
        for _ in range(3):
            wx = cx + rng.randint(-width // 2 + 4, width // 2 - 4)
            wy = rng.randint(20, max(21, height - 20))
            d.rectangle((wx, wy, wx + 3, wy + 3), fill=(255, 178, 92, 210))


def wheat_scene(img, seed):
    """农场破晓：琥珀地平线 + 树线/水塔剪影 + 长条云。"""
    rng = random.Random(seed)
    w, h = img.size
    draw_sun(img, 0.22, 0.34, (255, 176, 112), 30)
    draw_clouds(img, seed + 5,
                ((0.20, 10, (0.09, 0.24), 28), (0.34, 8, (0.12, 0.30), 20)),
                (188, 126, 118), alpha=80, blur=26)
    # 远树线：连绵低起伏，画在地平线一侧（贴图顶部）
    yy = []
    for x in range(w):
        u = x / w * 2 * math.pi
        yy.append(46
                  + 13 * math.sin(3 * u + 0.8)
                  + 7 * math.sin(11 * u + 2.1)
                  + 3 * math.sin(29 * u + 0.4))
    pts = [(0, 0)] + [(x, int(yy[x])) for x in range(w)] + [(w - 1, 0)]
    fill_shape(img, pts, (42, 45, 38), (12, 16, 16))
    # 零星高树，打断树线的规则感
    for _ in range(22):
        cx = rng.randint(0, w)
        th = rng.randint(40, 92)
        tw = rng.randint(4, 9)
        ImageDraw.Draw(img).polygon([(cx - tw, 0), (cx, th), (cx + tw, 0)],
                                    fill=(24, 28, 24, 255))
    # 水塔/谷仓剪影，给农场一个地标
    for cx, height, width in ((int(w * 0.18), 120, 46), (int(w * 0.72), 170, 60)):
        ImageDraw.Draw(img).rectangle((cx - width // 2, 0, cx + width // 2, height),
                                      fill=(34, 30, 26, 255))
        ImageDraw.Draw(img).polygon([(cx - width // 2 - 6, height),
                                     (cx, height + 26),
                                     (cx + width // 2 + 6, height)],
                                    fill=(28, 26, 24, 255))


THEMES = {
    "mz_city_dusk": dict(
        base=((214, 196, 178), (154, 164, 178), (104, 120, 146), 0.20),
        scene=city_scene, seed=20261126, color2="1.95 1.95 1.95",
    ),
    "mz_island_day": dict(
        base=((202, 224, 236), (110, 165, 215), (28, 82, 150), 0.18),
        scene=island_scene, seed=20261127, color2="1.45 1.45 1.45",
    ),
    "mz_wheat_dawn": dict(
        base=((248, 182, 128), (120, 112, 148), (44, 55, 95), 0.26),
        scene=wheat_scene, seed=20261128, color2="1.25 1.25 1.25",
    ),
    "mz_wheat_night": dict(
        base=((168, 126, 96), (52, 58, 82), (10, 14, 28), 0.20),
        scene=wheat_night_scene, seed=20261129, color2="0.95 0.95 0.95",
    ),
}


def write_vtf(img, path):
    r, g, b, a = img.split()
    raw = Image.merge("RGBA", (b, g, r, a)).tobytes()
    vtf = VTF(img.width, img.height, fmt=ImageFormats.BGRA8888,
              flags=(VTFFlags.NO_MIP | VTFFlags.NO_LOD | VTFFlags.EIGHTBITALPHA))
    vtf.get().copy_from(raw, format=ImageFormats.BGRA8888)
    out = BytesIO()
    vtf.save(out, version=(7, 4))
    Path(path).write_bytes(out.getvalue())


def main():
    for name, cfg in THEMES.items():
        top, mid, bottom, horizon = cfg["base"]
        pano = vertical_base(PANO, H, top, mid, bottom, horizon)
        cfg["scene"](pano, cfg["seed"])
        # 全景右边界对齐左边界，减少跨面接缝；再整体上下翻转，
        # 让贴图顶边=天顶、底边=地平线（实机验证过的方向）。
        pano.paste(pano.crop((0, 0, 1, H)), (PANO - 1, 0))
        pano = pano.transpose(Image.FLIP_TOP_BOTTOM)
        strips = []
        for face, idx in FACE_ORDER.items():
            face_img = pano.crop((idx * W, 0, (idx + 1) * W, H))
            write_vtf(face_img, OUT / f"{name}{face}.vtf")
            (OUT / f"{name}{face}.vmt").write_text(VMT.format(name=f"{name}{face}", color=cfg["color2"]), encoding="utf8")
            face_img.save(PREVIEW / f"{name}{face}.png")
            strips.append(face_img)
        strip = Image.new("RGBA", (W * 4, H))
        for i, im in enumerate(strips):
            strip.paste(im, (i * W, 0))
        strip.save(PREVIEW / f"{name}_strip.png")

        # up/dn：天顶与天底用纯色，避免渐变在立方体顶面形成一块亮楔子
        for face in ("up", "dn"):
            if face == "up":
                img = Image.new("RGBA", (UP, UP), (*cfg["base"][2], 255))
            else:
                img = Image.new("RGBA", (UP, UP), (*cfg["base"][0], 255))
            write_vtf(img, OUT / f"{name}{face}.vtf")
            (OUT / f"{name}{face}.vmt").write_text(VMT.format(name=f"{name}{face}", color=cfg["color2"]), encoding="utf8")
            img.save(PREVIEW / f"{name}{face}.png")
        print(name, "ok", len(list(OUT.glob(f"{name}*.vtf"))), "faces")


if __name__ == "__main__":
    main()
