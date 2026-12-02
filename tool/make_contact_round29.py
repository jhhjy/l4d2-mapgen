# -*- coding: utf-8 -*-
"""生成第二十九批终版 2×4 接触表：左环境、右细节，带中文标签。"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
WALK = ROOT / "reports" / "walk_run"
OUT = WALK / "round29_contact_sheet.png"

ROWS = [
    ("skyscraper_c2 · 广场第二张长椅", "round29_c2_bench_b.png", "round29_c2_bench_a.png"),
    ("metro_c2 · 售货机旁遗落行李", "round29_m2_luggage_c_a.png", "round29_m2_luggage_detail.png"),
    ("metro_c3 · 站台保洁拖把桶", "round29_m3_mopbucket_cross_a.png", "round29_m3_mopbucket_detail_crop.png"),
    ("island_c1 · 篝火旁白椅", "round29_i1_campchair_b.png", "round29_i1_campchair_a.png"),
]
CELL_W, CELL_H, LABEL_H = 620, 349, 34
canvas = Image.new("RGB", (CELL_W * 2, (CELL_H + LABEL_H) * len(ROWS)), (24, 24, 24))
draw = ImageDraw.Draw(canvas)
font = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 19)

for r, (title, left, right) in enumerate(ROWS):
    for c, name in enumerate((left, right)):
        img = Image.open(WALK / name).convert("RGB")
        img.thumbnail((CELL_W, CELL_H), Image.LANCZOS)
        cell = Image.new("RGB", (CELL_W, CELL_H), (24, 24, 24))
        cell.paste(img, ((CELL_W - img.width) // 2, (CELL_H - img.height) // 2))
        x, y = c * CELL_W, r * (CELL_H + LABEL_H)
        canvas.paste(cell, (x, y))
        view = "环境" if c == 0 else "细节"
        draw.text((x + 10, y + CELL_H + 6), f"{title} · {view}", fill=(235, 235, 235), font=font)

canvas.save(OUT, optimize=True)
print(OUT, canvas.size, OUT.stat().st_size)
