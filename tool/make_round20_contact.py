# -*- coding: utf-8 -*-
"""第二十批 4 张验收实拍拼成 2×2 接触表，并圈出新道具。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

SHOTS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\walk_run")
OUT = SHOTS / "round20_details_contact_20261123.jpg"
FONT_CJK = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"

# (文件, 地图, 说明, 原图 1280×720 上的新件中心)
ITEMS = [
    ("round20_m1_lobbychair_final_a.png", "metro_c1", "红色候车扶手椅 + 蓝色长椅/木箱", [(552, 438)]),
    ("round20_m2_streetbin6_a.png", "metro_c2", "绿色轮式垃圾桶 + 封闭商业亭", [(639, 420)]),
    ("round20_m3_luggage3_close_a.png", "metro_c3", "棕色滚轮行李箱 + 圆柱电话亭", [(637, 400)]),
    ("round20_maze_cart4_a.png", "maze_alone", "废弃购物车近景 + 广场地砖", [(637, 358)]),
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
d.text((MARGIN, 18), "第二十批：地铁候车角落 + 迷宫购物车（4 图 4 件）", font=title_font, fill=(240, 240, 240))
d.text((MARGIN, 52), "m1 红扶手椅、m2 绿色轮式垃圾桶、m3 棕色行李箱、maze 废弃购物车；只改 ENTITIES", font=small_font, fill=(170, 170, 170))

for idx, (file, label, desc, centers) in enumerate(ITEMS):
    r, c = divmod(idx, COLS)
    x = MARGIN + c * (CELL_W + GAP)
    y = HEADER + r * (CELL_H + LABEL_H + GAP)
    im = Image.open(SHOTS / file).convert("RGB").resize((CELL_W, CELL_H), Image.LANCZOS)
    canvas.paste(im, (x, y))
    for center in centers:
        # 原图坐标缩到 640×360 单元
        cx, cy = center[0] / 2, center[1] / 2
        rx, ry = 45, 38
        d.ellipse([x + cx - rx, y + cy - ry, x + cx + rx, y + cy + ry], outline=(255, 220, 70), width=3)
    bar_y = y + CELL_H
    d.rectangle([x, bar_y, x + CELL_W, bar_y + LABEL_H], fill=(38, 38, 38))
    d.text((x + 8, bar_y + 7), label, font=label_font, fill=(255, 210, 90))
    tw = d.textlength(label, font=label_font)
    d.text((x + tw + 34, bar_y + 8), desc, font=small_font, fill=(225, 225, 225))

d.text((MARGIN, H - 34), "黄圈为新道具；数据见 reports/all_maps_detail_round20_verify_20261123.json；不碰几何/PVS/nav/碰撞", font=small_font, fill=(150, 150, 150))

canvas.save(OUT, quality=92)
print(f"[WRITE] {OUT} {canvas.size}")
