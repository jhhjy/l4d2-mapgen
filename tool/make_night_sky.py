"""生成 v22 夜空盒：冷蓝渐变夜空 + 云带 + 月轮 + 星点。

之前的做法是把 c4m4 的 128×64 黄昏天空放大 4 倍再压色，云层会留下
明显的硬像素块。这里改成程序化天空：竖直渐变打底，几条柔化云带，
再叠月轮和星点。输出 512×256（up/dn 512×512）的 BGRA8888 VTF。
"""
from io import BytesIO
from pathlib import Path
import random

from PIL import Image, ImageDraw, ImageFilter
import srctools.vpk
from srctools.vtf import VTF, ImageFormats, VTFFlags

VPK = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk"
OUT = Path(r"maps\_ascent_assets\materials\skybox")
OUT.mkdir(parents=True, exist_ok=True)
W, H = 1024, 512
UP_SIZE = 512

# turn1 视角正对 bk/rt 两个面的交界；月亮放 rt 面，位置在画面右上方。
MOON_FACES = ("rt",)
MOON_U, MOON_V = 0.55, 0.30

VMT = """UnlitGeneric
{{
    $basetexture "skybox/{name}"
    $nofog 1
    $ignorez 1
}}
"""

TOP = (6, 10, 22)
MID = (18, 29, 46)
HOR = (44, 60, 82)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def vertical_base(w, h, seed):
    """统一的竖直渐变夜空底色；四个竖面完全一致，接缝处不会出现色差。

    贴图 V 方向在实机里是上下翻转的：图像顶部对应地平线，底部对应天顶。
    因此顶部给稍亮的蓝灰，底部压到近黑，画面才有“天幕”层次而不是一块平布。
    """
    img = Image.new("RGBA", (w, h))
    p = img.load()
    for y in range(h):
        t = y / max(1, h - 1)
        if t < 0.18:
            # 地平线附近留一点冷灰蓝，和雾色衔接。
            c = lerp((38, 52, 74), (28, 40, 60), t / 0.18)
        else:
            c = lerp((28, 40, 60), (6, 9, 20), (t - 0.18) / 0.82)
        for x in range(w):
            p[x, y] = (c[0], c[1], c[2], 255)
    return img


def draw_stars(img, seed, count=26, max_y=0.95):
    """稀疏、柔边的星点；不要用 1px 实心点，拉伸后会变成菱形/竖条。"""
    rng = random.Random(seed)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(count):
        x = rng.randrange(4, img.width - 4)
        y = rng.randrange(4, int(img.height * max_y))
        # 大部分是 1px 暗星，少数 2~3px；1024 宽下屏幕上是小圆点。
        r = rng.choice((1, 1, 1, 2, 2, 3))
        a = rng.randint(80, 165)
        if rng.random() < 0.22:
            col = (255, 238, 214)
        else:
            col = (176, 198, 236)
        d.ellipse((x - r, y - r, x + r, y + r),
                  fill=(col[0], col[1], col[2], a))
    layer = layer.filter(ImageFilter.GaussianBlur(1.2))
    img.alpha_composite(layer)


def draw_clouds(img, seed, face):
    """在 rt 面月亮附近加一层很薄的云带。

    天空盒的 alpha 不能半透明，否则会把背景透成黑洞；这里用 L 蒙版
    把不透明云色“压”进底图，最终 VTF 仍是全不透明。
    """
    if face != "rt":
        return
    w, h = img.size
    rng = random.Random(seed)
    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    # 两条横穿的薄云：一条压月亮下缘，一条在更高处，给夜空一点层次。
    for cy_frac, count, strength in ((0.50, 5, 34), (0.61, 4, 22)):
        for _ in range(count):
            cx = int(w * rng.uniform(0.05, 0.78))
            cy = int(h * (cy_frac + rng.uniform(-0.035, 0.035)))
            rx = int(w * rng.uniform(0.10, 0.24))
            ry = int(h * rng.uniform(0.010, 0.022))
            md.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=strength)
    mask = mask.filter(ImageFilter.GaussianBlur(9))
    mask = mask.point(lambda v: min(70, int(v * 0.55)))
    cloud = Image.new("RGBA", (w, h), (46, 58, 78, 255))
    img.alpha_composite(Image.composite(cloud, Image.new("RGBA", (w, h), (0, 0, 0, 0)), mask))


def draw_moon(img, u=MOON_U, v=MOON_V):
    """柔光晕 + 冷白月盘 + 月海；月盘不要太大，免得像探照灯。"""
    w, h = img.size
    cx, cy = int(w * u), int(h * v)
    # 天空面在竖直方向被拉伸，所以月盘画成横宽竖扁的椭圆，屏幕上才接近圆。
    rx, ry = 18, 12
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for grx, gry, a in ((80, 56, 9), (60, 42, 18), (42, 30, 32), (28, 20, 56)):
        gd.ellipse((cx - grx, cy - gry, cx + grx, cy + gry), fill=(150, 180, 255, a))
    glow = glow.filter(ImageFilter.GaussianBlur(14))
    img.alpha_composite(glow)

    moon = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(moon)
    # 从边缘到中心一圈圈提亮，避免实心白饼的塑料感。
    steps = 10
    for i in range(steps, 0, -1):
        t = i / steps
        col = lerp((150, 166, 192), (242, 245, 252), 1 - t)
        d.ellipse((cx - int(rx * t), cy - int(ry * t),
                   cx + int(rx * t), cy + int(ry * t)),
                  fill=(col[0], col[1], col[2], 255))
    # 几块很淡的月海/环形山；必须用不透明灰，半透明会把天空透成黑洞。
    craters = [(-6, -4, 4.0, 2.8, 255), (4, 2, 3.2, 2.2, 255),
               (2, -6, 2.0, 1.6, 255), (-2, 4, 2.4, 1.8, 255)]
    for dx, dy, crx, cry, a in craters:
        d.ellipse((cx + dx - crx, cy + dy - cry,
                   cx + dx + crx, cy + dy + cry),
                  fill=(174, 186, 204, a))
    # 低分辨率月盘直接放大有锯齿；轻微模糊把边缘吃掉，星空下更自然。
    moon = moon.filter(ImageFilter.GaussianBlur(0.9))
    img.alpha_composite(moon)


def _ridge_profile(w, seed, base, amp, peaks, rough=0.0):
    """生成一整圈 4096 宽的低多边形山脊，再裁成四个天空盒面。

    v80c 的 V 口是因为每个面独立山脊、首尾被强拉回同一高度。
    整圈山脊共享同一段曲线；再叠加高频起伏和非对称峰形，避免圆馒头感。
    """
    import math, random
    rng = random.Random(seed)
    y = []
    for x in range(w):
        u = x / w * 2.0 * math.pi
        v = (base
             + amp * (0.44
                      + 0.22 * math.sin(2 * u + 0.4)
                      + 0.13 * math.sin(5 * u + 1.7)
                      + 0.09 * math.sin(11 * u + 3.1)
                      + 0.05 * math.sin(23 * u + 0.8)))
        if rough:
            v += rough * (0.62 * math.sin(47 * u + 1.2)
                          + 0.38 * math.sin(89 * u + 4.4)
                          + 0.22 * math.sin(151 * u + 0.7))
        y.append(v)
    for cx, h, sw, skew in peaks:
        for x in range(w):
            d = abs(x - cx)
            d = min(d, w - d)
            width = sw * (1.0 + skew if x >= cx else 1.0 - skew)
            y[x] += h * math.exp(-(d / max(8, width)) ** 2)
    y[-1] = y[0]
    return y


def draw_mountains(img, seed, x_offset, panorama_w):
    """三层远山：后层高而偏冷灰，中层过渡，前层低而近黑。

    每层从山脊向下填充到贴图底边，并用竖直渐变代替纯色块；
    脊线再加一条很淡的月光边，夜景里才有“山”的体积而不是剪纸。
    """
    import random
    rng = random.Random(seed)
    w, h = img.size
    back_peaks = [(int(panorama_w * rng.uniform(0.01, 0.99)),
                   int(rng.uniform(18, 55)),
                   int(rng.uniform(24, 72)),
                   rng.uniform(-0.42, 0.42)) for _ in range(18)]
    mid_peaks = [(int(panorama_w * rng.uniform(0.01, 0.99)),
                  int(rng.uniform(12, 38)),
                  int(rng.uniform(20, 58)),
                  rng.uniform(-0.36, 0.36)) for _ in range(14)]
    near_peaks = [(int(panorama_w * rng.uniform(0.01, 0.99)),
                   int(rng.uniform(8, 26)),
                   int(rng.uniform(18, 46)),
                   rng.uniform(-0.30, 0.30)) for _ in range(10)]

    layers = (
        (_ridge_profile(panorama_w, seed + 3, h - 350, 95, back_peaks, 9.0),
         (26, 39, 58, 255), (9, 14, 24, 255)),
        (_ridge_profile(panorama_w, seed + 7, h - 285, 72, mid_peaks, 6.0),
         (15, 23, 37, 255), (5, 8, 15, 255)),
        (_ridge_profile(panorama_w, seed + 11, h - 235, 50, near_peaks, 3.5),
         (8, 12, 22, 255), (2, 3, 7, 255)),
    )
    for profile, top_col, bot_col in layers:
        mask = Image.new("L", (w, h), 0)
        md = ImageDraw.Draw(mask)
        pts = [(0, h)] + [(x, max(0, min(h - 1, int(profile[x_offset + x])))) for x in range(w)] + [(w - 1, h)]
        md.polygon(pts, fill=255)
        grad = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        gp = grad.load()
        for y in range(h):
            t = y / max(1, h - 1)
            c = tuple(int(top_col[i] * (1 - t) + bot_col[i] * t) for i in range(3))
            for x in range(w):
                gp[x, y] = (c[0], c[1], c[2], 255)
        img.paste(grad, (0, 0), mask)


def write_hdr_vtf(img, path):
    """写一份 RGBA16161616F 的 HDR 天空盒面。

    sky 着色器在 HDR 管线下只认 $hdrbasetexture；LDR 的 BGRA8888 会被
    报成“not a texture value”。这里把 8 位图转成线性半浮点，保证
    HDR 与 LDR 看到同一片山脊，而不是退回默认天空。
    """
    import numpy as np
    w, h = img.size
    arr = np.asarray(img.convert("RGBA"), dtype=np.float32) / 255.0
    arr[..., :3] = np.power(arr[..., :3], 2.2)
    arr[..., 3] = 1.0
    arr16 = np.clip(arr * 65535.0, 0, 65535).astype("<u2")
    raw = arr16.tobytes()
    vtf = VTF(w, h, fmt=ImageFormats.RGBA16161616,
              flags=(VTFFlags.NO_MIP | VTFFlags.NO_LOD))
    vtf.get().copy_from(raw, format=ImageFormats.RGBA16161616)
    out = BytesIO()
    vtf.save(out, version=(7, 4))
    Path(path).write_bytes(out.getvalue())


def main():
    for face in ("ft", "bk", "lf", "rt", "up", "dn"):
        if face in ("up", "dn"):
            w = h = UP_SIZE
        else:
            w, h = W, H
        if face in ("ft", "bk", "lf", "rt"):
            img = vertical_base(w, h, 20261125 + ord(face[0]))
            draw_stars(img, 20261125 + ord(face[0]), 50, 0.95)
            if face in MOON_FACES:
                draw_moon(img, 0.30, 0.36)
            draw_clouds(img, 20261125 + ord(face[0]) + 17, face)
            # v80d：整圈山脊按 ft/rt/bk/lf 顺序裁成四面，跨面连续。
            draw_mountains(img, 20261125, {"ft": 0, "lf": 1, "bk": 2, "rt": 3}[face] * w, w * 4)
        elif face == "up":
            # 天顶：比竖面上缘更暗，星点更密
            img = Image.new("RGBA", (w, h))
            p = img.load()
            for y in range(h):
                t = y / (h - 1)
                c = lerp((4, 7, 16), (13, 19, 32), t)
                for x in range(w):
                    p[x, y] = (c[0], c[1], c[2], 255)
            draw_stars(img, 7781, 70, 0.95)
            if "up" in MOON_FACES:
                draw_moon(img, MOON_U, MOON_V)
        else:
            # 天底：基本不会被看到，给一个接近地平的深灰蓝
            img = Image.new("RGBA", (w, h))
            p = img.load()
            for y in range(h):
                t = y / (h - 1)
                c = lerp((10, 15, 24), (30, 40, 54), t)
                for x in range(w):
                    p[x, y] = (c[0], c[1], c[2], 255)

        name = f"maze_ascent_night{face}"
        # 写 VTF：BGRA8888；PIL 的 RGBA 顺序和 VTF 的 BGRA 不同，必须换通道。
        r, g, b, a = img.split()
        raw = Image.merge("RGBA", (b, g, r, a)).tobytes()
        vtf = VTF(
            img.width, img.height, fmt=ImageFormats.BGRA8888,
            flags=(VTFFlags.NO_MIP | VTFFlags.NO_LOD
                   | VTFFlags.EIGHTBITALPHA),
        )
        vtf.get().copy_from(raw, format=ImageFormats.BGRA8888)
        out = BytesIO()
        vtf.save(out, version=(7, 4))
        (OUT / f"{name}.vtf").write_bytes(out.getvalue())
        (OUT / f"{name}.vmt").write_text(VMT.format(name=name), encoding="utf8")
        img.save(OUT / f"{name}.png")
        print(face, img.size, (OUT / f"{name}.vtf").stat().st_size)


if __name__ == "__main__":
    main()
