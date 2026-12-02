# -*- coding: utf-8 -*-
"""R130 实拍对照与细节裁切：Before 空地面 / After 候车长椅。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REP = ROOT / "reports"
BEFORE = REP / "r130_metro_c3_before_showpos.png"
AFTER = REP / "r130_metro_c3_final_default.png"
COMPARE = REP / "r130_metro_c3_compare.png"
CROP = REP / "r130_metro_c3_detail_crop.png"

FONT = r"C:\Windows\Fonts\msyh.ttc"


def label(img, text):
    """在左上角加半透明标签，保留原画面。"""
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONT, 26)
    w = draw.textlength(text, font=font)
    draw.rectangle([12, 12, 36 + int(w), 54], fill=(0, 0, 0, 150))
    draw.text((24, 18), text, font=font, fill=(255, 255, 255, 255))


def main():
    before = Image.open(BEFORE).convert("RGB")
    after = Image.open(AFTER).convert("RGB")
    assert before.size == after.size == (1280, 720), (before.size, after.size)

    b = before.copy()
    a = after.copy()
    label(b, "改动前：空地面")
    label(a, "改动后：夜班遗留")
    canvas = Image.new("RGB", (2560, 720), (20, 20, 20))
    canvas.paste(b, (0, 0))
    canvas.paste(a, (1280, 0))
    canvas.save(COMPARE)

    # 垃圾桶与报纸同框，保留完整轮廓、墙脚和地面阴影
    detail = after.crop((520, 60, 1245, 570))
    detail = detail.resize((detail.width * 2, detail.height * 2), Image.LANCZOS)
    detail.save(CROP)
    print(COMPARE, COMPARE.stat().st_size)
    print(CROP, CROP.stat().st_size)


if __name__ == "__main__":
    main()
