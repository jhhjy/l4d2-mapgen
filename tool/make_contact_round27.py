# -*- coding: utf-8 -*-
"""生成第二十七批终版 2×4 接触表：四图各两机位，带中文标签。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
WALK = ROOT / "reports" / "walk_run"
OUT = WALK / "round27_contact_sheet.png"

ROWS = [
    ("metro_c2 · 站台行李车", "round27_m2_luggagecart5_final_a.png", "round27_m2_luggagecart5_final_b.png"),
    ("metro_c3 · 站台售货机", "round27_m3_vending2_b.png", "round27_m3_vending3_b.png"),
    ("skyscraper_c1 · 广场邮筒", "round27_c1_mailbox_a.png", "round27_c1_mailbox_b.png"),
    ("maze_alone · 广场垃圾箱", "round27_maze_dumpster3_a.png", "round27_maze_dumpster3_b.png"),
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
        view = "机位一" if c == 0 else "机位二"
        draw.text((x + 10, y + CELL_H + 6), f"{title} · {view}", fill=(235, 235, 235), font=font)

canvas.save(OUT, optimize=True)
print(OUT, canvas.size, OUT.stat().st_size)
