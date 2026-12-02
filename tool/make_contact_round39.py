# -*- coding: utf-8 -*-
"""第 39 轮 11 图近景接触表：3 列 x 4 行，底部留白写图名。"""
from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
RUN = ROOT / "reports/walk_run"
MAPS = [
    ("skyscraper_c1", "高楼 c1"),
    ("skyscraper_c2", "高楼 c2"),
    ("skyscraper_c3", "高楼 c3"),
    ("metro_c1", "地铁 c1"),
    ("metro_c2", "地铁 c2"),
    ("metro_c3", "地铁 c3"),
    ("maze_alone", "迷宫"),
    ("island_c1", "海岛 c1"),
    ("island_c2", "海岛 c2"),
    ("island_c3", "海岛 c3"),
    ("wheat_c1", "农场 c1"),
]
TW, TH, LABEL = 480, 270, 30
COLS = 3
ROWS = (len(MAPS) + COLS - 1) // COLS
TITLE_H = 56
canvas = Image.new("RGB", (COLS * TW, TITLE_H + ROWS * (TH + LABEL)), (28, 28, 28))
draw = ImageDraw.Draw(canvas)
font = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 17)
title_font = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 26)
draw.text((18, 13), "第 39 轮 · 11 图休息/补给角（2026-11-25）", fill=(255, 220, 130), font=title_font)
for i, (name, label) in enumerate(MAPS):
    p = RUN / f"r39close_{name}_a.png"
    im = Image.open(p).convert("RGB").resize((TW, TH))
    x = (i % COLS) * TW
    y = TITLE_H + (i // COLS) * (TH + LABEL)
    canvas.paste(im, (x, y))
    draw.text((x + 10, y + TH + 6), label, fill=(240, 240, 240), font=font)
out = RUN / "round39_contact_sheet.jpg"
canvas.save(out, quality=88)
print(out, canvas.size)
