# -*- coding: utf-8 -*-
"""把第八批 10 张实拍拼成 4x3 接触表，附地图名与道具说明。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

SHOTS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\walk_run")
OUT = SHOTS / "round8_details_contact_20261122.jpg"
FONT_CJK = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"

ITEMS = [
    ("round8_c1g_a.png", "skyscraper_c1", "报刊架 newspaper_dispensers（替换原红色卡座）"),
    ("round8_c2_a.png", "skyscraper_c2", "蓝色邮筒 mail_dropbox"),
    ("round8_c3_a.png", "skyscraper_c3", "废弃购物车 shopping_cart001"),
    ("round8_m1_a.png", "metro_c1", "披萨盒 garbage_pizza_box"),
    ("round8_m2_a.png", "metro_c2", "报纸堆 newspaperstack01"),
    ("round8_m3_a.png", "metro_c3", "泡沫杯堆 styrofoam_cups"),
    ("round8_i1_a.png", "island_c1", "手推车 metal_cart"),
    ("round8_i2_a.png", "island_c2", "塑料椅 plastic_chair001"),
    ("round8_i3_a.png", "island_c3", "塑料椅 plastic_chair001"),
    ("round8_wheat_a.png", "wheat_c1", "手推车 metal_cart"),
]

COLS, ROWS = 4, 3
CELL_W, CELL_H = 640, 360
LABEL_H, GAP, MARGIN, HEADER, FOOTER = 34, 12, 20, 78, 34
W = MARGIN * 2 + COLS * CELL_W + (COLS - 1) * GAP
H = HEADER + ROWS * (CELL_H + LABEL_H) + (ROWS - 1) * GAP + FOOTER
canvas = Image.new("RGB", (W, H), (24, 24, 24))
d = ImageDraw.Draw(canvas)

title_font = ImageFont.truetype(FONT_BOLD, 30)
label_font = ImageFont.truetype(FONT_CJK, 17)
small_font = ImageFont.truetype(FONT_CJK, 14)
d.text((MARGIN, 18), "第八批：10 图 9 新增 + c1 报刊架替换", font=title_font, fill=(240, 240, 240))
d.text((MARGIN, 52), "c1 已从花坛移到东侧空地；全部 prop_dynamic_override / solid=0；PVS 11/11 未变，c1 单图 smoke PASS", font=small_font, fill=(170, 170, 170))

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

# 最后两个空格放说明
for blank_idx in (len(ITEMS), len(ITEMS) + 1):
    r, c = divmod(blank_idx, COLS)
    x = MARGIN + c * (CELL_W + GAP)
    y = HEADER + r * (CELL_H + LABEL_H + GAP)
    d.rectangle([x, y, x + CELL_W, y + CELL_H], fill=(34, 34, 34))
    if blank_idx == len(ITEMS):
        lines = [
            "本轮只补视觉道具，不碰几何、PVS、",
            "nav、碰撞和已验收玩法链路。",
            "",
            "迷宫本批跳过：已有 84 个 prop，",
            "再塞小件只会更乱。",
        ]
        for i, line in enumerate(lines):
            d.text((x + 18, y + 26 + i * 30), line, font=small_font, fill=(200, 200, 200))
    else:
        lines = [
            "c1 旧 booth01 实际是红色餐厅卡座，",
            "不是报刊亭；本轮换成四台报刊箱，",
            "并整体移到花坛东侧空地。",
            "",
            "所有新件实拍可见，可穿过。",
        ]
        for i, line in enumerate(lines):
            d.text((x + 18, y + 26 + i * 30), line, font=small_font, fill=(200, 200, 200))

canvas.save(OUT, quality=92)
print(f"[WRITE] {OUT} {canvas.size}")
