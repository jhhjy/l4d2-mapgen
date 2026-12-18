# -*- coding: utf-8 -*-
"""把一组 albedo/法线预览拼成联系表，便于一次性目检（每格带名称与关键指标）"""
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

def main():
    src = sys.argv[1] if len(sys.argv) > 1 else r"D:\L4D2_Work\_r566_ground"
    dst = sys.argv[2] if len(sys.argv) > 2 else os.path.join(src, "contact.png")
    names = [f[:-4] for f in sorted(os.listdir(src)) if f.endswith(".png") and not f.endswith("_n.png")
             and not f.startswith("contact")]
    tile = 320
    cols = 4
    rows = (len(names) + cols - 1) // cols
    sheet = Image.new("RGB", (tile * cols, (tile + 24) * rows), (16, 16, 16))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 15)
    except Exception:
        font = ImageFont.load_default()
    for i, n in enumerate(names):
        r, c = divmod(i, cols)
        im = Image.open(os.path.join(src, n + ".png")).convert("RGB").resize((tile, tile), Image.LANCZOS)
        sheet.paste(im, (c * tile, r * (tile + 24)))
        lum = np.asarray(im.convert("L"), np.float32)
        p5, p50, p95 = np.percentile(lum, [5, 50, 95])
        d.text((c * tile + 5, r * (tile + 24) + tile + 3),
               f"{n}  P50={p50:.0f}  span={p95 - p5:.0f}", fill=(210, 210, 210), font=font)
    sheet.save(dst)
    print("联系表 ->", dst, sheet.size)

if __name__ == "__main__":
    main()