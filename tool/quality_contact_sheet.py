# -*- coding: utf-8 -*-
"""生成质量 A/B 接触表与 wheat 回归证据图。"""
from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
RUN = ROOT / "reports" / "walk_run"
OUT1 = RUN / "quality_success_ab.jpg"
OUT2 = RUN / "quality_wheat_regression.jpg"
FONT = r"C:\Windows\Fonts\msyh.ttc"


def font(size: int):
    return ImageFont.truetype(FONT, size)


def cover(im: Image.Image, w: int, h: int):
    im = im.convert("RGB")
    ratio = max(w / im.width, h / im.height)
    im = im.resize((int(im.width * ratio), int(im.height * ratio)), Image.LANCZOS)
    x = (im.width - w) // 2
    y = (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def sheet(rows, cols, labels, path, panel=(640, 360), header=36):
    W, H = cols * panel[0], rows * (panel[1] + header)
    canvas = Image.new("RGB", (W, H), (18, 18, 18))
    d = ImageDraw.Draw(canvas)
    for i, (src, label) in enumerate(zip(labels, labels)):
        pass
    for i, src in enumerate(labels):
        pass
    # 重新按 labels 与 images 分离
    return canvas


def build(images_labels, cols, path, panel=(640, 360), header=36):
    rows = (len(images_labels) + cols - 1) // cols
    W, H = cols * panel[0], rows * (panel[1] + header)
    canvas = Image.new("RGB", (W, H), (18, 18, 18))
    d = ImageDraw.Draw(canvas)
    for i, (src, label) in enumerate(images_labels):
        r, c = divmod(i, cols)
        x, y = c * panel[0], r * (panel[1] + header)
        d.rectangle([x, y, x + panel[0] - 1, y + header], fill=(30, 30, 30))
        d.text((x + 12, y + 6), label, font=font(20), fill=(235, 235, 235))
        canvas.paste(cover(Image.open(src), *panel), (x, y + header))
        d.rectangle([x, y + header, x + panel[0] - 1, y + header + panel[1] - 1], outline=(60, 60, 60))
    canvas.save(path, quality=92)
    print(f"[WRITE] {path} {canvas.size}")


def main():
    build([
        (RUN / "quality_c1_base_a.png", "BEFORE 高楼 c1"),
        (RUN / "quality_after_c1_a.png", "AFTER 高楼 c1 (final)"),
        (RUN / "round38_i1_a.png", "BEFORE 海岛 c1"),
        (RUN / "quality_after_i1_a.png", "AFTER 海岛 c1 (HDR 补齐)"),
        (RUN / "round38_m1_a.png", "BEFORE 地铁 c1"),
        (RUN / "quality_after_m1_a.png", "AFTER 地铁 c1 (final)"),
    ], 3, OUT1)

    build([
        (RUN / "round38_wheat_a.png", "农场 c1 原版"),
        (RUN / "quality_after_wheat_a.png", "final 后（黑，已回滚）"),
        (RUN / "quality_rollback_wheat_a.png", "回滚后（正常）"),
    ], 3, OUT2)


if __name__ == "__main__":
    main()
