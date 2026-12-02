# -*- coding: utf-8 -*-
"""第80轮：生成 4 张分层雨幕纹理（远雨/近雨），并用 srctools 直接写成 VTF。

为什么要自己生成纹理：
- 原 coord2map/rain_overlay 是 2048 的粗白斜线，实拍里像一层白纱；
- 自定义大图里 env_screenoverlay 能显示，但需要更细、更淡、有远近层次的雨；
- 远雨：细、淡、密；近雨：粗、亮、疏，四层叠加后才有雨幕的纵深感。
"""
from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw
from srctools import vtf
from srctools.vtf import ImageFormats

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OUT = ROOT / "materials" / "coord2map"
GAME_MAT = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map")
OUT.mkdir(parents=True, exist_ok=True)


def draw_rain(seed: int, *, count: int, w_min: int, w_max: int, l_min: int, l_max: int,
              a_min: int, a_max: int, color: tuple[int, int, int], angle_deg: float) -> Image.Image:
    """画一张透明底雨幕纹理。angle 是雨丝相对竖直方向的倾角，右侧倾斜。"""
    rng = random.Random(seed)
    size = 1024
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    dx = math.tan(math.radians(angle_deg))
    for _ in range(count):
        x = rng.uniform(-size * 0.3, size * 1.3)
        y = rng.uniform(-size, size * 1.2)
        length = rng.uniform(l_min, l_max)
        width = rng.uniform(w_min, w_max)
        alpha = rng.randint(a_min, a_max)
        # 一条雨丝从 (x,y) 斜向下画到 (x+dx*length, y+length)
        p0 = (x, y)
        p1 = (x + dx * length, y + length)
        draw.line([p0, p1], fill=(*color, alpha), width=max(1, int(round(width))))
        # 两端加一点渐隐，让雨丝不像生硬的线段
        for t in (0.12, 0.88):
            px = x + dx * length * t
            py = y + length * t
            r = max(1, int(round(width * 0.9)))
            draw.ellipse([px - r, py - r, px + r, py + r], fill=(*color, max(0, alpha // 3)))
    return img


def save_vtf(img: Image.Image, path: Path) -> None:
    """把 PIL RGBA 图写成 VTF；alpha 必须保留，所以用 RGBA8888。"""
    tex = vtf.VTF(img.width, img.height, fmt=ImageFormats.RGBA8888)
    # 保持 Pillow 的 RGBA 顺序；VMT 不再带 vertexcolor，颜色由 VTF 直接决定。
    tex.get().copy_from(img.tobytes(), format=ImageFormats.RGBA8888)
    tex.compute_mipmaps()
    with path.open("wb") as f:
        # L4D2 的 VTF 版本兼容到 7.4，默认 7.5 会导致 env_screenoverlay 找不到材质、出现紫黑格
        tex.save(f, version=(7, 4))
    print(path.name, path.stat().st_size)


def save_vmt(name: str, alpha: float) -> None:
    # $vertexalpha 让引擎按 VTF 的 alpha 透出背景；$vertexcolor 会把雨丝乘成绿色，必须去掉。
    text = f'''"UnlitGeneric"\n{{\n\t"$basetexture" "coord2map/{name}"\n\t"$translucent" "1"\n\t"$vertexalpha" "1"\n}}\n'''
    (OUT / f"{name}.vmt").write_text(text, encoding="utf-8")
    print(name + ".vmt")


def main() -> None:
    # 远雨两组：细密淡，负责整体雨幕
    for idx in (1, 2):
        im = draw_rain(1100 + idx, count=680, w_min=1, w_max=2, l_min=30, l_max=90,
                       a_min=32, a_max=72, color=(180, 196, 215), angle_deg=6.0)
        save_vtf(im, OUT / f"rain_far_{idx}.vtf")
        save_vmt(f"rain_far_{idx}", 0.72)
    # 近雨两组：少而粗，负责镜头前的雨线
    for idx in (1, 2):
        im = draw_rain(2200 + idx, count=220, w_min=1, w_max=3, l_min=60, l_max=150,
                       a_min=65, a_max=140, color=(200, 215, 232), angle_deg=11.0)
        save_vtf(im, OUT / f"rain_near_{idx}.vtf")
        save_vmt(f"rain_near_{idx}", 0.58)
    # 复制到游戏 materials，方便不打包也能预览
    GAME_MAT.mkdir(parents=True, exist_ok=True)
    for f in OUT.iterdir():
        if f.suffix.lower() in (".vtf", ".vmt"):
            (GAME_MAT / f.name).write_bytes(f.read_bytes())
    print("copied to game materials")


if __name__ == "__main__":
    main()
