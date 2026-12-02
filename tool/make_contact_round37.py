# -*- coding: utf-8 -*-
"""生成第三十七批终版 2×4 接触表：左环境、右细节，带中文标签。"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
WALK = ROOT / "reports" / "walk_run"
OUT = WALK / "round37_contact_sheet.png"

ROWS = [
    ("skyscraper_c1 · 旅客休息沙发", "round37_c1_sofa_a.png", "round37_c1_sofa_b.png"),
    ("metro_c1 · 站台候车边桌", "round37_m1_sidetable_a.png", "round37_m1_sidetable_b.png"),
    ("island_c1 · 营地折叠桌", "round37_i1_foldingtable_a.png", "round37_i1_foldingtable_b.png"),
    ("wheat_c1 · 农场野餐桌", "round37_wheat_patio3_a.png", "round37_wheat_patio3_b.png"),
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
