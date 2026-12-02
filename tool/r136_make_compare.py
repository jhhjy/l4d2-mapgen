# -*- coding: utf-8 -*-
"""R136：把基线/最终图和发电机细节裁成对比图。"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REPORTS = ROOT / "reports"
A = REPORTS / "r136_wheat_c3_before.png"
B = REPORTS / "r136_wheat_c3_radio_default.png"
LOOK = REPORTS / "r136_wheat_c3_radio_look.png"
OUT = REPORTS / "r136_wheat_c3_compare.png"
CROP = REPORTS / "r136_wheat_c3_radio_crop.png"


def font(size: int):
    """优先用微软雅黑，失败回退默认字体。"""
    for p in (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"):
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            continue
    return ImageFont.load_default()


def main():
    """生成左右对比与细节放大。"""
    a = Image.open(A).convert("RGB")
    b = Image.open(B).convert("RGB")
    label_h = 54
    gap = 12
    w, h = a.size
    canvas = Image.new("RGB", (w * 2 + gap, h + label_h), (18, 20, 24))
    canvas.paste(a, (0, label_h))
    canvas.paste(b, (w + gap, label_h))
    draw = ImageDraw.Draw(canvas)
    draw.text((18, 12), "基线：只有军用卡车", fill=(230, 230, 230), font=font(26))
    draw.text((w + gap + 18, 12), "R136：卡车西侧通信发电机 + 红色信标", fill=(230, 230, 230), font=font(26))
    canvas.save(OUT, quality=92)

    # 细节从 look 图裁出，放大 2 倍，保留天线、红色信标和轮子。
    crop = Image.open(LOOK).convert("RGB").crop((395, 120, 650, 410)).resize((510, 580), Image.LANCZOS)
    crop.save(CROP, quality=92)
    print(f"SAVED {OUT} {canvas.size}")
    print(f"SAVED {CROP} {crop.size}")


if __name__ == "__main__":
    main()
