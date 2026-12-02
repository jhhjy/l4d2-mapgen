# -*- coding: utf-8 -*-
"""R152：生成 maze_alone 灭火器前后并排图和 3× 细节图。"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REPORTS = ROOT / "reports"
BEFORE = REPORTS / "r152_maze_alone_extinguisher_before_up.png"
AFTER = REPORTS / "r152_maze_alone_extinguisher_final.png"
COMPARE = REPORTS / "r152_maze_alone_compare.png"
CROP = REPORTS / "r152_maze_alone_extinguisher_crop.png"
BOX = (790, 110, 990, 350)


def label(img: Image.Image, text: str) -> Image.Image:
    """左上角加半透明标题条。"""
    out = img.convert("RGB").copy()
    draw = ImageDraw.Draw(out, "RGBA")
    draw.rectangle((0, 0, 330, 34), fill=(0, 0, 0, 170))
    draw.text((10, 9), text, fill=(255, 255, 255, 255))
    return out


def main() -> None:
    """输出并排对比与裁切。"""
    before = Image.open(BEFORE).convert("RGB")
    after = Image.open(AFTER).convert("RGB")
    b = label(before, "BEFORE: exit sign only")
    a = label(after, "AFTER: R152 extinguisher")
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
