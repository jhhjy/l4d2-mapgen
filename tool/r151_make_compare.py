# -*- coding: utf-8 -*-
"""R151：生成 maze_c3 发电机前后并排图和 3× 细节图。"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REPORTS = ROOT / "reports"
BEFORE = REPORTS / "r151_maze_c3_generator_trial2.png"
AFTER = REPORTS / "r151_maze_c3_generator_final.png"
COMPARE = REPORTS / "r151_maze_c3_compare.png"
CROP = REPORTS / "r151_maze_c3_generator_crop.png"
BOX = (480, 240, 660, 430)


def label(img: Image.Image, text: str) -> Image.Image:
    """左上角加半透明标题条。"""
    out = img.convert("RGB").copy()
    draw = ImageDraw.Draw(out, "RGBA")
    draw.rectangle((0, 0, 320, 34), fill=(0, 0, 0, 170))
    draw.text((10, 9), text, fill=(255, 255, 255, 255))
    return out


def main() -> None:
    """输出并排对比与裁切。"""
    before = Image.open(BEFORE).convert("RGB")
    after = Image.open(AFTER).convert("RGB")
    b = label(before, "BEFORE: R148 floodlight only")
    a = label(after, "AFTER: R151 generator trailer")
    cmp_img = Image.new("RGB", (before.width * 2, before.height))
    cmp_img.paste(b, (0, 0))
    cmp_img.paste(a, (before.width, 0))
    cmp_img.save(COMPARE)

    bc = before.crop(BOX).resize(((BOX[2] - BOX[0]) * 3, (BOX[3] - BOX[1]) * 3), Image.LANCZOS)
    ac = after.crop(BOX).resize(((BOX[2] - BOX[0]) * 3, (BOX[3] - BOX[1]) * 3), Image.LANCZOS)
    crop = Image.new("RGB", (bc.width * 2, bc.height))
    crop.paste(label(bc, "BEFORE CROP 3x"), (0, 0))
    crop.paste(label(ac, "AFTER CROP 3x"), (bc.width, 0))
    crop.save(CROP)

    print(f"SAVED {COMPARE} {cmp_img.size}")
    print(f"SAVED {CROP} {crop.size}")


if __name__ == "__main__":
    main()
