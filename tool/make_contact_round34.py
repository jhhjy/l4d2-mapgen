# -*- coding: utf-8 -*-
"""生成第三十四批终版 2×4 接触表：左环境、右细节，带中文标签。"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
WALK = ROOT / "reports" / "walk_run"
OUT = WALK / "round34_contact_sheet.png"

# 每行一张地图，左侧环境机位、右侧细节机位，均使用本轮最终成片。
# i1 的细节图是低机位补拍 propane3_a；环境仍用 propane2_a。
ROWS = [
    ("metro_c3 · 保洁角失物行李箱", "round34_m3_suitcase4_a.png", "round34_m3_suitcase4_b.png"),
    ("skyscraper_c1 · 广场 ATM 旁绿植", "round34_c1_planter3_a.png", "round34_c1_planter3_b.png"),
    ("island_c1 · 营地烧烤炉旁丙烷气罐", "round34_i1_propane2_a.png", "round34_i1_propane3_a.png"),
    ("wheat_c1 · 农场油泵旁汽油桶", "round34_wheat_gascan_a.png", "round34_wheat_gascan_b.png"),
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
