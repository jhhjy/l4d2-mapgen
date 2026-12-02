# -*- coding: utf-8 -*-
"""生成第二十八批终版 2×4 接触表：四图各两张，带中文标签。"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
WALK = ROOT / "reports" / "walk_run"
OUT = WALK / "round28_contact_sheet.png"

ROWS = [
    ("skyscraper_c2 · 长椅旁烟灰柱", "round28_c2_ashtray2_a.png", "round28_c2_ashtray2_b.png"),
    ("skyscraper_c3 · 圆桌旁塑料椅", "round28_c3_chair2_a.png", "round28_c3_chair5_a.png"),
    ("metro_c1 · 报刊箱补报堆", "round28_m1_newsstack2_a.png", "round28_m1_newsstack3_b.png"),
    ("maze_alone · 撤离蒙布堆", "round28_maze_tarp_b.png", "round28_maze_tarp_detail.png"),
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
