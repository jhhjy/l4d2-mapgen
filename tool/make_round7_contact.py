# -*- coding: utf-8 -*-
"""把第七批 11 张实拍拼成 3x4 接触表，附地图名与道具说明。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

SHOTS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\walk_run")
OUT = SHOTS / "round7_details_contact_20261122.jpg"
FONT_CJK = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"

ITEMS = [
    ("round7_c1_a.png", "skyscraper_c1", "红色卡座 booth01 + 木箱"),
    ("round7_c2_a.png", "skyscraper_c2", "施工桶 traffic_barrel + 油桶"),
    ("round7_c3_a.png", "skyscraper_c3", "木箱 + 施工桶"),
    ("round7_m1_a.png", "metro_c1", "油桶 + 木箱"),
    ("round7_m2_a.png", "metro_c2", "施工桶 + 垃圾桶"),
    ("round7_m3_a.png", "metro_c3", "油桶 + 小木箱"),
    ("round7_maze_a.png", "maze_alone", "垃圾堆 + 木箱"),
    ("round7_i1_a.png", "island_c1", "油桶 + 木箱"),
    ("round7_i2_a.png", "island_c2", "火桶 + 油桶"),
    ("round7_i3_a.png", "island_c3", "火桶 + 垃圾桶"),
    ("round7_wheat_a.png", "wheat_c1", "施工桶 + 木箱"),
]

COLS, ROWS = 3, 4
CELL_W, CELL_H = 640, 360
LABEL_H, GAP, MARGIN, HEADER, FOOTER = 34, 12, 20, 78, 34
W = MARGIN * 2 + COLS * CELL_W + (COLS - 1) * GAP
H = HEADER + ROWS * (CELL_H + LABEL_H) + (ROWS - 1) * GAP + FOOTER
canvas = Image.new("RGB", (W, H), (24, 24, 24))
d = ImageDraw.Draw(canvas)

title_font = ImageFont.truetype(FONT_BOLD, 30)
label_font = ImageFont.truetype(FONT_CJK, 17)
small_font = ImageFont.truetype(FONT_CJK, 14)
d.text((MARGIN, 18), "第七批：11 图 22 件生活/施工道具", font=title_font, fill=(240, 240, 240))
d.text((MARGIN, 52), "全部 prop_dynamic_override / solid=0；PVS 11/11 未变，smoke 11/11 PASS", font=small_font, fill=(170, 170, 170))

for idx, (file, label, desc) in enumerate(ITEMS):
    r, c = divmod(idx, COLS)
    x = MARGIN + c * (CELL_W + GAP)
    y = HEADER + r * (CELL_H + LABEL_H + GAP)
    im = Image.open(SHOTS / file).convert("RGB").resize((CELL_W, CELL_H), Image.LANCZOS)
    canvas.paste(im, (x, y))
    # 标签栏
    bar_y = y + CELL_H
    d.rectangle([x, bar_y, x + CELL_W, bar_y + LABEL_H], fill=(38, 38, 38))
    d.text((x + 8, bar_y + 7), label, font=label_font, fill=(255, 210, 90))
    tw = d.textlength(label, font=label_font)
    d.text((x + tw + 40, bar_y + 8), desc, font=small_font, fill=(225, 225, 225))

# 最后一个空格放说明
last_r, last_c = divmod(len(ITEMS), COLS)
x = MARGIN + last_c * (CELL_W + GAP)
y = HEADER + last_r * (CELL_H + LABEL_H + GAP)
d.rectangle([x, y, x + CELL_W, y + CELL_H], fill=(34, 34, 34))
lines = [
    "本轮每图只补一组生活/施工痕迹，",
    "不碰几何、PVS、nav、碰撞。",
    "",
    "全部实体可穿过（solid=0）。",
    "高楼 c1 的 booth01 实际是红色卡座，",
    "不是报刊亭，实拍已确认渲染。",
]
for i, line in enumerate(lines):
    d.text((x + 18, y + 26 + i * 30), line, font=small_font, fill=(200, 200, 200))

canvas.save(OUT, quality=92)
print(f"[WRITE] {OUT} {canvas.size}")
