# -*- coding: utf-8 -*-
"""R251：生成屋顶检修台 before/after 上下对照图与局部裁切。"""
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports")
before = Image.open(ROOT / "r251_skyscraper_c2_deck_before.png").convert("RGB")
after = Image.open(ROOT / "r251_skyscraper_c2_deck_after.png").convert("RGB")
w, h = before.size
gap = 4
out = Image.new("RGB", (w, h * 2 + gap), (20, 20, 20))
out.paste(before, (0, 0))
out.paste(after, (0, h + gap))
draw = ImageDraw.Draw(out)
# 只用短标签区分上下，不遮挡画面。
draw.rectangle((0, 0, 138, 24), fill=(0, 0, 0))
draw.text((7, 5), "BEFORE  R251", fill=(230, 230, 230))
draw.rectangle((0, h + gap, 138, h + gap + 24), fill=(0, 0, 0))
draw.text((7, h + gap + 5), "AFTER  R251", fill=(230, 230, 230))
out.save(ROOT / "r251_skyscraper_c2_deck_compare.png")

# 局部裁切：保留台面、踏步、AC、排风与灯杆。
crop = after.crop((330, 90, 980, 650))
crop.save(ROOT / "r251_skyscraper_c2_deck_after_crop.png")
print(ROOT / "r251_skyscraper_c2_deck_compare.png", out.size)
print(ROOT / "r251_skyscraper_c2_deck_after_crop.png", crop.size)
