# -*- coding: utf-8 -*-
"""第二十二批 4 张验收实拍拼成 2×2 接触表，并圈出新道具。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

SHOTS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\walk_run")
OUT = SHOTS / "round22_details_contact_20261123.jpg"
FONT_CJK = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"

# (文件, 地图, 说明, 原图 1280×720 上的新件中心与圈半径)
ITEMS = [
    ("round22_m1_hotelcart_final_a.png", "metro_c1", "黄色行李推车 + 红椅/列车侧墙", [(600, 460, 95, 70)]),
    ("round22_m2_directory_final_a.png", "metro_c2", "liberty mall 导视牌 + 蓝长椅/绿桶", [(642, 370, 130, 105)]),
    ("round22_m3_fountain_final_a.png", "metro_c3", "公共饮水台 + 站台边沿/蓝长椅", [(666, 370, 34, 48)]),
    ("round22_c1_pushcart_a.png", "skyscraper_c1", "两轮手推货车 + 出租车/餐车", [(510, 382, 72, 48)]),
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
d.text((MARGIN, 18), "第二十二批：地铁站台遗留物 + 高楼广场手推车（4 图 4 件）", font=title_font, fill=(240, 240, 240))
d.text((MARGIN, 52), "m1 行李推车、m2 商场导视牌、m3 公共饮水台、c1 两轮手推货车；只改 ENTITIES", font=small_font, fill=(170, 170, 170))

for idx, (file, label, desc, circles) in enumerate(ITEMS):
    r, c = divmod(idx, COLS)
    x = MARGIN + c * (CELL_W + GAP)
    y = HEADER + r * (CELL_H + LABEL_H + GAP)
    im = Image.open(SHOTS / file).convert("RGB").resize((CELL_W, CELL_H), Image.LANCZOS)
    canvas.paste(im, (x, y))
    for cx, cy, rx, ry in circles:
        # 原图坐标缩到 640×360 单元
        cx, cy, rx, ry = cx / 2, cy / 2, rx / 2, ry / 2
        d.ellipse([x + cx - rx, y + cy - ry, x + cx + rx, y + cy + ry], outline=(255, 220, 70), width=3)
    bar_y = y + CELL_H
    d.rectangle([x, bar_y, x + CELL_W, bar_y + LABEL_H], fill=(38, 38, 38))
    d.text((x + 8, bar_y + 7), label, font=label_font, fill=(255, 210, 90))
    tw = d.textlength(label, font=label_font)
    d.text((x + tw + 34, bar_y + 8), desc, font=small_font, fill=(225, 225, 225))

d.text((MARGIN, H - 34), "黄圈为新道具；数据见 reports/all_maps_detail_round22_verify_20261123.json；不碰几何/PVS/nav/碰撞", font=small_font, fill=(150, 150, 150))

canvas.save(OUT, quality=92)
print(f"[WRITE] {OUT} {canvas.size}")
