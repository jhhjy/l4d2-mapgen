# -*- coding: utf-8 -*-
"""生成第三十二批终版 2×4 接触表：左环境、右细节，带中文标签。"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
WALK = ROOT / "reports" / "walk_run"
OUT = WALK / "round32_contact_sheet.png"

# 每行一张地图，左侧环境机位、右侧细节机位，均使用本轮最终成片。
ROWS = [
    ("skyscraper_c1 · 花坛南侧白塑料椅", "round32_c1_cafechair_env4_a.png", "round32_c1_cafechair_final_b.png"),
    ("skyscraper_c2 · 废弃出租车旁木椅", "round32_c2_streetchair_final_a.png", "round32_c2_streetchair_final_b.png"),
    ("skyscraper_c3 · 喷泉前玩具熊", "round32_c3_teddy_final_a.png", "round32_c3_teddy_final_b.png"),
    ("metro_c1 · 候车长椅东侧排队柱", "round32_m1_linepost_env3_a.png", "round32_m1_linepost_final_b.png"),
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
