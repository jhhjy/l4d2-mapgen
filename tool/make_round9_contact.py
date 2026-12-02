# -*- coding: utf-8 -*-
"""把第九批 7 张实拍拼成 4x2 接触表，附地图名与道具说明。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

SHOTS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\walk_run")
OUT = SHOTS / "round9_details_contact_20261123.jpg"
FONT_CJK = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"

ITEMS = [
    ("round9b_c1b_a.png", "skyscraper_c1", "野餐桌 table_picnic（替换坏伞桌）"),
    ("round9_c2_a.png", "skyscraper_c2", "破损路牌框 sign_broken2_frame"),
    ("round9b_c3c_a.png", "skyscraper_c3", "野餐桌 table_picnic（替换坏伞桌）"),
    ("round9_i1_a.png", "island_c1", "野餐桌 table_picnic"),
    ("round9_i2_a.png", "island_c2", "冰桶 plastic_icechest001"),
    ("round9_i3_a.png", "island_c3", "冰桶 plastic_icechest001"),
    ("round9_wheat_a.png", "wheat_c1", "午餐桌 table_picnic"),
]

COLS, ROWS = 4, 2
CELL_W, CELL_H = 640, 360
LABEL_H, GAP, MARGIN, HEADER, FOOTER = 34, 12, 20, 78, 34
W = MARGIN * 2 + COLS * CELL_W + (COLS - 1) * GAP
H = HEADER + ROWS * (CELL_H + LABEL_H) + (ROWS - 1) * GAP + FOOTER
canvas = Image.new("RGB", (W, H), (24, 24, 24))
d = ImageDraw.Draw(canvas)

title_font = ImageFont.truetype(FONT_BOLD, 30)
label_font = ImageFont.truetype(FONT_CJK, 17)
small_font = ImageFont.truetype(FONT_CJK, 14)
d.text((MARGIN, 18), "第九批：7 图各补 1 件生活/营地道具", font=title_font, fill=(240, 240, 240))
d.text((MARGIN, 52), "c1/c3 伞桌模型实拍失败，回退后改用 table_picnic；全部 prop_dynamic_override / solid=0；PVS 未变，7/7 smoke PASS", font=small_font, fill=(170, 170, 170))

for idx, (file, label, desc) in enumerate(ITEMS):
    r, c = divmod(idx, COLS)
    x = MARGIN + c * (CELL_W + GAP)
    y = HEADER + r * (CELL_H + LABEL_H + GAP)
    im = Image.open(SHOTS / file).convert("RGB").resize((CELL_W, CELL_H), Image.LANCZOS)
    canvas.paste(im, (x, y))
    bar_y = y + CELL_H
    d.rectangle([x, bar_y, x + CELL_W, bar_y + LABEL_H], fill=(38, 38, 38))
    d.text((x + 8, bar_y + 7), label, font=label_font, fill=(255, 210, 90))
    tw = d.textlength(label, font=label_font)
    d.text((x + tw + 34, bar_y + 8), desc, font=small_font, fill=(225, 225, 225))

# 右下空格放本轮说明
r, c = divmod(len(ITEMS), COLS)
x = MARGIN + c * (CELL_W + GAP)
y = HEADER + r * (CELL_H + LABEL_H + GAP)
d.rectangle([x, y, x + CELL_W, y + CELL_H], fill=(34, 34, 34))
lines = [
    "本轮只补视觉道具，不碰几何、PVS、",
    "nav、碰撞和已验收玩法链路。",
    "",
    "踩坑：round_table_umbrella001 只",
    "渲染伞柱+底座，c1/c3 已回退换桌。",
]
for i, line in enumerate(lines):
    d.text((x + 18, y + 26 + i * 30), line, font=small_font, fill=(200, 200, 200))

canvas.save(OUT, quality=92)
print(f"[WRITE] {OUT} {canvas.size}")
