# -*- coding: utf-8 -*-
"""生成第五批八图实拍接触表，以及塑料箱类名修正前后对照图。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\walk_run")
FONT = r"C:\Windows\Fonts\msyh.ttc"

ITEMS = [
    ("m1_round5b_a.png", "地铁 c1：塑料箱 + 原垃圾堆"),
    ("m2_round5d_a.png", "地铁 c2：塑料箱 + 新垃圾堆"),
    ("m3_round5b_a.png", "地铁 c3：塑料箱 + 新垃圾堆"),
    ("i1_round5_a.png", "海岛 c1：木托盘 + 塑料箱"),
    ("i2_round5_a.png", "海岛 c2：木托盘 + 塑料箱"),
    ("i3_round5b_a.png", "海岛 c3：轮胎 + 垃圾堆 + 塑料箱"),
    ("maze_round5_a.png", "迷宫：木托盘修正后可见"),
    ("wheat_round5_a.png", "农场：木托盘修正后可见"),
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
    draw.text((20, 14), "L4D2 11 图纯视觉细节 · 第五批实拍（2026-11-22）", font=font_title, fill=(255, 255, 255))
    for i, (name, label) in enumerate(ITEMS):
        col, row = i % cols, i // cols
        x = col * cell_w
        y = 56 + row * (cell_h + label_h)
        im = fit(Image.open(BASE / name).convert("RGB"), cell_w, cell_h)
        out.paste(im, (x, y))
        draw.rectangle((x, y + cell_h, x + cell_w, y + cell_h + label_h), fill=(30, 30, 30))
        draw.text((x + 10, y + cell_h + 6), label, font=font_small, fill=(255, 255, 255))
    out.save(BASE / "round5_details_contact_20261122.jpg", quality=92)

    # 塑料箱类名修正前后对照
    before = Image.open(BASE / "m3_round5_close_a.png").convert("RGB")
    after = Image.open(BASE / "m3_round5_cratefix_a.png").convert("RGB")
    w, h = 960, 540
    panel = Image.new("RGB", (w * 2, h + 52), (18, 18, 18))
    panel.paste(fit(before, w, h), (0, 52))
    panel.paste(fit(after, w, h), (w, 52))
    pd = ImageDraw.Draw(panel)
    pd.text((16, 12), "修正前：prop_dynamic，塑料箱不显示", font=font_title, fill=(255, 190, 190))
    pd.text((w + 16, 12), "修正后：prop_dynamic_override，塑料箱出现", font=font_title, fill=(190, 255, 190))
    panel.save(BASE / "round5_cratefix_before_after_20261122.jpg", quality=92)
    print("contact", out.size)
    print("before_after", panel.size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
