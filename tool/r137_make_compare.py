# -*- coding: utf-8 -*-
"""R137：生成 island_c1 撤离油灯的基线/最终对比和细节图。"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REPORTS = ROOT / "reports"
A = REPORTS / "r137_island_c1_before.png"
B = REPORTS / "r137_island_c1_lantern_final2.png"
OUT = REPORTS / "r137_island_c1_compare.png"
CROP = REPORTS / "r137_island_c1_lantern_crop.png"


def font(size: int):
    """优先微软雅黑，失败回退默认字体。"""
    for path in (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"):
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            continue
    return ImageFont.load_default()


def main() -> None:
    """左右拼接并裁出油灯细节。"""
    a = Image.open(A).convert("RGB")
    b = Image.open(B).convert("RGB")
    label_h = 54
    gap = 12
    w, h = a.size
    canvas = Image.new("RGB", (w * 2 + gap, h + label_h), (18, 20, 24))
    canvas.paste(a, (0, label_h))
    canvas.paste(b, (w + gap, label_h))
    draw = ImageDraw.Draw(canvas)
    draw.text((18, 12), "基线：撤离货盘+救生圈，甲板无灯", fill=(230, 230, 230), font=font(24))
    draw.text((w + gap + 18, 12), "R137：托盘左前补油灯，落在甲板面", fill=(230, 230, 230), font=font(24))
    canvas.save(OUT, quality=92)

    # 从最终图裁出灯体、底座和地面接触，放大 3 倍。
    crop = Image.open(B).convert("RGB").crop((365, 125, 505, 280)).resize((420, 495), Image.LANCZOS)
    crop.save(CROP, quality=92)
    print(f"SAVED {OUT} {canvas.size}")
    print(f"SAVED {CROP} {crop.size}")


if __name__ == "__main__":
    main()
