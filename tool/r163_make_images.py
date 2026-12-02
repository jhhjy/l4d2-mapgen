# -*- coding: utf-8 -*-
"""R163：生成行李推车的前后对照图、裁切图，并统计黄色袋体像素。"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REPORTS = ROOT / "reports"
BEFORE = REPORTS / "r163_skyscraper_c1_before_up.png"
AFTER = REPORTS / "r163_skyscraper_c1_hotelcart_up2.png"
COMPARE = REPORTS / "r163_skyscraper_c1_compare.png"
CROP = REPORTS / "r163_skyscraper_c1_hotelcart_crop.png"
ROI = (760, 30, 1160, 320)

FONT_PATH = r"C:\Windows\Fonts\msyh.ttc"


def font(size: int) -> ImageFont.FreeTypeFont:
    """优先用微软雅黑，缺失时回退默认字体。"""
    try:
        return ImageFont.truetype(FONT_PATH, size)
    except OSError:
        return ImageFont.load_default()


def yellow_count(image: Image.Image) -> int:
    """统计 ROI 内黄袋像素，量化新增物。"""
    crop = image.crop(ROI).convert("RGB")
    count = 0
    for r, g, b in crop.getdata():
        if r > 135 and g > 105 and b < 95 and r > g + 8:
            count += 1
    return count


def main() -> None:
    """拼接对照并输出裁切。"""
    before = Image.open(BEFORE).convert("RGB")
    after = Image.open(AFTER).convert("RGB")

    # 裁切黄袋与推车轮架，保留垃圾桶作为环境参照。
    after.crop(ROI).save(CROP)

    panel_w, panel_h = 624, 351
    canvas = Image.new("RGB", (1280, 720), (12, 12, 12))
    draw = ImageDraw.Draw(canvas)
    draw.text((10, 18), "R163 基线：装卸区右侧空位", fill=(238, 238, 238), font=font(22))
    draw.text((650, 18), "R163：黑地垫右侧酒店行李推车", fill=(238, 238, 238), font=font(22))
    canvas.paste(before.resize((panel_w, panel_h), Image.LANCZOS), (8, 58))
    canvas.paste(after.resize((panel_w, panel_h), Image.LANCZOS), (648, 58))
    draw.text(
        (10, 680),
        "skyscraper_c1 抬视角 70 步；仅追加 prop_dynamic_override，solid 0，纯视觉。",
        fill=(182, 182, 182),
        font=font(18),
    )
    canvas.save(COMPARE)

    result = {
        "round": "R163",
        "roi": list(ROI),
        "yellow_pixels_before": yellow_count(before),
        "yellow_pixels_after": yellow_count(after),
        "compare": str(COMPARE),
        "crop": str(CROP),
    }
    print(result)


if __name__ == "__main__":
    main()
