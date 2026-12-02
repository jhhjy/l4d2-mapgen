# -*- coding: utf-8 -*-
"""第十三批 4 张验收实拍拼成 2×2 接触表。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

SHOTS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\walk_run")
OUT = SHOTS / "round13_details_contact_20261123.jpg"
FONT_CJK = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"

ITEMS = [
    ("round13_clean_i1_a.png", "island_c1", "石圈营火盆 firepit_campground + 桌/烤架"),
    ("round13_clean_i2_a.png", "island_c2", "第三把塑料椅 + 野餐桌/三椅"),
    ("round13_clean_i3_a.png", "island_c3", "绿色睡袋 sleeping_bag1 + 火桶/桌"),
    ("round13_clean_wheat_a.png", "wheat_c1", "蓝色睡袋 sleeping_bag2 + 草垛/谷仓"),
]

COLS, ROWS = 2, 2
CELL_W, CELL_H = 640, 360
LABEL_H, GAP, MARGIN, HEADER, FOOTER = 34, 12, 20, 78, 44
W = MARGIN * 2 + COLS * CELL_W + (COLS - 1) * GAP
H = HEADER + ROWS * (CELL_H + LABEL_H) + (ROWS - 1) * GAP + FOOTER
canvas = Image.new("RGB", (W, H), (24, 24, 24))
d = ImageDraw.Draw(canvas)

title_font = ImageFont.truetype(FONT_BOLD, 30)
label_font = ImageFont.truetype(FONT_CJK, 17)
small_font = ImageFont.truetype(FONT_CJK, 14)
d.text((MARGIN, 18), "第十三批：海岛/农场露营生活件（4 图 4 件）", font=title_font, fill=(240, 240, 240))
d.text((MARGIN, 52), "i1 营火盆、i2 第三把塑料椅、i3/wheat 睡袋；PVS 未变，4/4 smoke PASS", font=small_font, fill=(170, 170, 170))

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

d.text((MARGIN, H - 34), "数据见 reports/all_maps_detail_round13_verify_20261123.json；只补视觉道具，不碰几何/PVS/nav/碰撞", font=small_font, fill=(150, 150, 150))

canvas.save(OUT, quality=92)
print(f"[WRITE] {OUT} {canvas.size}")
