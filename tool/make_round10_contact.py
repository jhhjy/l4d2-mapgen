# -*- coding: utf-8 -*-
"""第十批 3 张实拍拼成接触表。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

SHOTS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\walk_run")
OUT = SHOTS / "round10_details_contact_20261123.jpg"
FONT_CJK = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"

ITEMS = [
    ("round10_i1_a.png", "island_c1", "营地烧烤架 bbq_grill + 野餐桌"),
    ("round10_i2_a.png", "island_c2", "营地垃圾桶 trashcan01"),
    ("round10_wheatb_a.png", "wheat_c1", "农场烧烤架 bbq_grill + 午餐桌"),
]

COLS, ROWS = 3, 1
CELL_W, CELL_H = 640, 360
LABEL_H, GAP, MARGIN, HEADER, FOOTER = 34, 12, 20, 78, 44
W = MARGIN * 2 + COLS * CELL_W + (COLS - 1) * GAP
H = HEADER + ROWS * (CELL_H + LABEL_H) + (ROWS - 1) * GAP + FOOTER
canvas = Image.new("RGB", (W, H), (24, 24, 24))
d = ImageDraw.Draw(canvas)

title_font = ImageFont.truetype(FONT_BOLD, 30)
label_font = ImageFont.truetype(FONT_CJK, 17)
small_font = ImageFont.truetype(FONT_CJK, 14)
d.text((MARGIN, 18), "第十批：3 张小地图各补 1 件生活/营地道具", font=title_font, fill=(240, 240, 240))
d.text((MARGIN, 52), "全部 prop_dynamic_override / solid=0；PVS 未变，3/3 smoke PASS；i1/wheat 烤架与桌成组", font=small_font, fill=(170, 170, 170))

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

d.text((MARGIN, H - 34), "本轮只补视觉道具，不碰几何、PVS、nav、碰撞；数据见 reports/all_maps_detail_round10_verify_20261123.json", font=small_font, fill=(150, 150, 150))

canvas.save(OUT, quality=92)
print(f"[WRITE] {OUT} {canvas.size}")
