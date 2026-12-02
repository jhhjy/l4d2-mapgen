# -*- coding: utf-8 -*-
"""R232：裁剪并放大 after 图里的落点区域，确认轮胎是否真的渲染出来。"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports")


def crop(name: str, box: tuple[int, int, int, int], out: str) -> None:
    """裁一块并放大 3 倍。"""
    im = Image.open(ROOT / name).convert("RGB")
    c = im.crop(box)
    c = c.resize((c.width * 3, c.height * 3), Image.NEAREST)
    d = ImageDraw.Draw(c)
    d.rectangle((0, 0, c.width - 1, c.height - 1), outline=(255, 0, 0), width=2)
    c.save(ROOT / out)
    print(out, c.size)


if __name__ == "__main__":
    crop("r232_island_c2_tire_after_b.png", (560, 300, 840, 470), "r232_crop_b.png")
    crop("r232_island_c2_tire_after.png", (560, 520, 840, 700), "r232_crop_a.png")
