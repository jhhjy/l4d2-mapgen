# -*- coding: utf-8 -*-
"""生成第三十一批终版 2×4 接触表：左环境、右细节，带中文标签。"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
WALK = ROOT / "reports" / "walk_run"
OUT = WALK / "round31_contact_sheet.png"

# 每行一张地图，左侧环境机位、右侧细节机位，均使用本轮最终成片。
ROWS = [
    ("metro_c2 · 行李堆旁拖把桶", "round31_m2_mopbucket_final_a.png", "round31_m2_mopbucket_final_b.png"),
    ("metro_c3 · 站台保洁角垃圾桶", "round31_m3_trashcan_final_a.png", "round31_m3_trashcan_final_b.png"),
    ("island_c3 · 码头营地烧烤炉", "round31_i3_grill_final_a.png", "round31_i3_grill_final_b.png"),
    ("island_c1 · 篝火第二把白椅", "round31_i1_campchair_final_a.png", "round31_i1_campchair_final_b.png"),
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
