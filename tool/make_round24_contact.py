# -*- coding: utf-8 -*-
"""第二十三批 4 张验收实拍拼成 2×2 接触表，并圈出新道具。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

SHOTS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\walk_run")
OUT = SHOTS / "round24_details_contact_20261123.jpg"
FONT_CJK = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"

# (文件, 地图, 说明, 原图 1280×720 上的新件中心与圈半径)
ITEMS = [
    ("round24_c1_cafetable_final_a.png", "skyscraper_c1", "露天圆桌 + 花坛/绿色长椅", [(640, 458, 72, 48)]),
    ("round24_c2_snackmachine_final_a.png", "skyscraper_c2", "零食售货机 + 报刊箱/出租车", [(760, 520, 82, 138)]),
    ("round24_c3_icemachine_final_a.png", "skyscraper_c3", "制冰机 + 喷泉/STOP 牌", [(530, 350, 60, 52)]),
    ("round24_m1_cooler_final_a.png", "metro_c1", "玻璃门饮料冷柜 + 蓝长椅/拖把桶", [(535, 405, 55, 115)]),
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
d.text((MARGIN, 18), "第二十四批：高楼三图街角服务设施 + 地铁站台饮料冷柜（4 图 4 件）", font=title_font, fill=(240, 240, 240))
d.text((MARGIN, 52), "c1 露天圆桌、c2 零食售货机、c3 制冰机、m1 饮料冷柜；只改 ENTITIES", font=small_font, fill=(170, 170, 170))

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

d.text((MARGIN, H - 34), "黄圈为新道具；数据见 reports/all_maps_detail_round24_verify_20261123.json；不碰几何/PVS/nav/碰撞", font=small_font, fill=(150, 150, 150))

canvas.save(OUT, quality=92)
print(f"[WRITE] {OUT} {canvas.size}")
