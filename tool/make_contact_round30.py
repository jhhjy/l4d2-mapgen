# -*- coding: utf-8 -*-
"""生成第三十批终版 2×4 接触表：左环境、右细节，带中文标签。"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
WALK = ROOT / "reports" / "walk_run"
OUT = WALK / "round30_contact_sheet.png"

# 每行一张地图，左侧环境机位、右侧细节机位，均使用本轮最终成片。
ROWS = [
    ("skyscraper_c1 · 长椅旁烟灰柱", "round30_c1_ashtray_e_a.png", "round30_c1_ashtray_b.png"),
    ("skyscraper_c3 · 圆桌第二把白椅", "round30_c3_chair2_d_a.png", "round30_c3_chair2_d_b.png"),
    ("metro_c1 · 站台蓝色长椅旁垃圾桶", "round30_m1_trashcan_a.png", "round30_m1_trashcan_c_a.png"),
    ("island_c2 · 野餐桌旁金属垃圾桶", "round30_i2_trashcan_a.png", "round30_i2_trashcan_b.png"),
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
