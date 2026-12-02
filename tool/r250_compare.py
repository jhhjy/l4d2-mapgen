# -*- coding: utf-8 -*-
"""R250：把 c3 低台 before/after 按同一机位上下拼接为对照图。"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BEFORE = ROOT / "reports" / "r250_maze_c3_lowdeck_before.png"
AFTER = ROOT / "reports" / "r250_maze_c3_lowdeck_after.png"
OUT = ROOT / "reports" / "r250_maze_c3_lowdeck_compare.png"


def label(img: Image.Image, text: str) -> None:
    """在左上角画半透明黑底白字，便于并排验收。"""
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 360, 38), fill=(0, 0, 0, 180))
    d.text((10, 10), text, fill=(255, 255, 255))


def main() -> int:
    """上下拼接并保存 1280×1544 对照图。"""
    before = Image.open(BEFORE).convert("RGB")
    after = Image.open(AFTER).convert("RGB")
    if before.size != (1280, 720) or after.size != (1280, 720):
        raise SystemExit(f"尺寸异常: {before.size} / {after.size}")
    canvas = Image.new("RGB", (1280, before.height + after.height), (0, 0, 0))
    canvas.paste(before, (0, 0))
    canvas.paste(after, (0, before.height))
    # 画面文字使用中文；PIL 默认字体只能画 ASCII，无法保证中文字形，故用英文标签。
    label(canvas, "R250 maze_c3 BEFORE: direct floor line")
    label(Image.new("RGB", (1, 1)), "")  # 保留占位，避免误以为有中文标签
    canvas.paste(Image.open(AFTER).convert("RGB"), (0, before.height))
    d = ImageDraw.Draw(canvas)
    d.rectangle((0, before.height, 360, before.height + 38), fill=(0, 0, 0, 180))
    d.text((10, before.height + 10), "R250 maze_c3 AFTER: offset low deck", fill=(255, 255, 255))
    canvas.save(OUT)
    print(f"{OUT} {canvas.size}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
