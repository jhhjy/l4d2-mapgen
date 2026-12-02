# -*- coding: utf-8 -*-
"""R165：生成 island_c2 西墙急救柜前后对照图、裁切图，并统计变化像素。"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REPORTS = ROOT / "reports"
BEFORE = REPORTS / "r165_island_c2_before_up.png"
AFTER = REPORTS / "r165_island_c2_firstaid_final.png"
COMPARE = REPORTS / "r165_island_c2_compare.png"
CROP = REPORTS / "r165_island_c2_firstaid_crop.png"
ROI = (685, 250, 790, 340)
FONT_PATH = r"C:\Windows\Fonts\msyh.ttc"


def font(size: int) -> ImageFont.FreeTypeFont:
    """优先用微软雅黑，缺失时回退默认字体。"""
    try:
        return ImageFont.truetype(FONT_PATH, size)
    except OSError:
        return ImageFont.load_default()


def changed_pixels() -> int:
    """统计 ROI 内前后差异明显的像素，量化新增物。"""
    b = Image.open(BEFORE).convert("RGB").crop(ROI)
    a = Image.open(AFTER).convert("RGB").crop(ROI)
    diff = ImageChops.difference(b, a).convert("L")
    return sum(1 for v in diff.getdata() if v > 30)


def main() -> None:
    """拼接同机位对照并输出裁切。"""
    before = Image.open(BEFORE).convert("RGB")
    after = Image.open(AFTER).convert("RGB")
    after.crop(ROI).resize((420, 360), Image.LANCZOS).save(CROP)

    panel_w, panel_h = 624, 351
    canvas = Image.new("RGB", (1280, 720), (12, 12, 12))
    draw = ImageDraw.Draw(canvas)
    draw.text((10, 18), "R165 基线：消防箱 / 救生圈 / 毛巾架", fill=(238, 238, 238), font=font(22))
    draw.text((650, 18), "R165：救生圈右侧壁挂急救柜", fill=(238, 238, 238), font=font(22))
    canvas.paste(before.resize((panel_w, panel_h), Image.LANCZOS), (8, 58))
    canvas.paste(after.resize((panel_w, panel_h), Image.LANCZOS), (648, 58))
    draw.text(
        (10, 680),
        "island_c2 出生安全屋西墙；仅追加 prop_dynamic_override，solid 0，纯视觉。",
        fill=(182, 182, 182),
        font=font(18),
    )
    canvas.save(COMPARE)

    result = {
        "round": "R165",
        "roi": list(ROI),
        "changed_pixels": changed_pixels(),
        "compare": str(COMPARE),
        "crop": str(CROP),
    }
    print(result)


if __name__ == "__main__":
    main()
