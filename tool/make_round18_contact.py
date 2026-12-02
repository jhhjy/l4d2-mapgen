# -*- coding: utf-8 -*-
"""第十八批 4 张验收实拍拼成 2×2 接触表，并圈出新道具。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

SHOTS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\walk_run")
OUT = SHOTS / "round18_details_contact_20261123.jpg"
FONT_CJK = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"

# (文件, 地图, 说明, 原图 1280×720 上的新件中心)
ITEMS = [
    ("round18_m2_vending_final_a.png", "metro_c2", "黑色自动售货机 COLD DRINKS + 站台/报堆", [(700, 430)]),
    ("round18_m3_newspaper3_a.png", "metro_c3", "四台报刊箱 + 站台柱/油桶", [(620, 400)]),
    ("round18_maze_trashbin_a.png", "maze_alone", "黑色轮式垃圾桶 + 纸箱/木箱", [(645, 500)]),
    ("round18_i2_tirestack_a.png", "island_c2", "三只旧轮胎堆 + 木托盘/黄桶", [(640, 445)]),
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
d.text((MARGIN, 18), "第十八批：地铁售货机 + 站台报刊箱 + 迷宫垃圾桶 + 海岛轮胎堆（4 图 4 件）", font=title_font, fill=(240, 240, 240))
d.text((MARGIN, 52), "m2 售货机、m3 报刊箱、maze 轮式垃圾桶、i2 三胎堆；只改 ENTITIES", font=small_font, fill=(170, 170, 170))

for idx, (file, label, desc, centers) in enumerate(ITEMS):
    r, c = divmod(idx, COLS)
    x = MARGIN + c * (CELL_W + GAP)
    y = HEADER + r * (CELL_H + LABEL_H + GAP)
    im = Image.open(SHOTS / file).convert("RGB").resize((CELL_W, CELL_H), Image.LANCZOS)
    canvas.paste(im, (x, y))
    for center in centers:
        cx, cy = center[0] / 2, center[1] / 2
        rx, ry = 45, 38
        d.ellipse([x + cx - rx, y + cy - ry, x + cx + rx, y + cy + ry], outline=(255, 220, 70), width=3)
    bar_y = y + CELL_H
    d.rectangle([x, bar_y, x + CELL_W, bar_y + LABEL_H], fill=(38, 38, 38))
    d.text((x + 8, bar_y + 7), label, font=label_font, fill=(255, 210, 90))
    tw = d.textlength(label, font=label_font)
    d.text((x + tw + 34, bar_y + 8), desc, font=small_font, fill=(225, 225, 225))

d.text((MARGIN, H - 34), "黄圈为新道具；数据见 reports/all_maps_detail_round18_verify_20261123.json；不碰几何/PVS/nav/碰撞", font=small_font, fill=(150, 150, 150))

canvas.save(OUT, quality=92)
print(f"[WRITE] {OUT} {canvas.size}")
