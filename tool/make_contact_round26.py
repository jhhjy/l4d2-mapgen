# -*- coding: utf-8 -*-
"""生成第二十六批终版 2×4 接触表：四图各两机位，带中文标签。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
WALK = ROOT / "reports" / "walk_run"
OUT = WALK / "round26_contact_sheet.png"

ROWS = [
    ("skyscraper_c2 · 长椅", "round26_c2_bench2_a.png", "round26_c2_bench2_b.png"),
    ("skyscraper_c3 · 圆桌", "round26_c3_table2_a.png", "round26_c3_table2_b.png"),
    ("metro_c1 · 四联报刊箱", "round26_m1_newsboxes_final_a.png", "round26_m1_newsboxes_final_b.png"),
    ("island_c3 · 营地椅", "round26_i3_campchair_a.png", "round26_i3_campchair_b.png"),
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
        view = "环境机位" if c == 0 else "近景机位"
        draw.text((x + 10, y + CELL_H + 6), f"{title} · {view}", fill=(235, 235, 235), font=font)

canvas.save(OUT, optimize=True)
print(OUT, canvas.size, OUT.stat().st_size)
