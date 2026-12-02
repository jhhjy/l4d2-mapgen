# -*- coding: utf-8 -*-
"""生成第六批 8 张实拍接触表。"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BASE = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\walk_run")
FONT = r"C:\Windows\Fonts\msyh.ttc"

ITEMS = [
    ("c1_round6_a.png", "高楼 c1：新木托盘"),
    ("c2_round6_a.png", "高楼 c2：新木托盘 + 原垃圾箱"),
    ("c3_round6_a.png", "高楼 c3：新轮胎"),
    ("i1_round6_a.png", "海岛 c1：新轮胎 + 原托盘/塑料箱"),
    ("i2_round6_a.png", "海岛 c2：新垃圾堆 + 原托盘/塑料箱"),
    ("i3_round6_a.png", "海岛 c3：新木托盘 + 原垃圾堆/轮胎/箱"),
    ("wheat_round6_a.png", "农场：新轮胎 + 原木托盘"),
    ("wheat_round6_b.png", "农场：第二草垛 + 原草垛"),
]


def fit(im: Image.Image, w: int, h: int) -> Image.Image:
    """等比缩放后居中裁切到目标尺寸。"""
    r = max(w / im.width, h / im.height)
    im = im.resize((int(im.width * r), int(im.height * r)))
    left = (im.width - w) // 2
    top = (im.height - h) // 2
    return im.crop((left, top, left + w, top + h))


def main() -> int:
    font_title = ImageFont.truetype(FONT, 26)
    font_small = ImageFont.truetype(FONT, 20)
    cell_w, cell_h = 640, 360
    label_h = 38
    cols, rows = 4, 2
    out = Image.new("RGB", (cell_w * cols, (cell_h + label_h) * rows + 56), (18, 18, 18))
    draw = ImageDraw.Draw(out)
    draw.text((20, 14), "L4D2 11 图纯视觉细节 · 第六批低密度 7 图实拍（2026-11-22）", font=font_title, fill=(255, 255, 255))
    for i, (name, label) in enumerate(ITEMS):
        col, row = i % cols, i // cols
        x = col * cell_w
        y = 56 + row * (cell_h + label_h)
        im = fit(Image.open(BASE / name).convert("RGB"), cell_w, cell_h)
        out.paste(im, (x, y))
        draw.rectangle((x, y + cell_h, x + cell_w, y + cell_h + label_h), fill=(30, 30, 30))
        draw.text((x + 10, y + cell_h + 6), label, font=font_small, fill=(255, 255, 255))
    out.save(BASE / "round6_details_contact_20261122.jpg", quality=92)
    print("contact", out.size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
