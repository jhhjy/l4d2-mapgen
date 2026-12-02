# -*- coding: utf-8 -*-
"""第十四批 4 张验收实拍拼成 2×2 接触表，并圈出新道具。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

SHOTS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\walk_run")
OUT = SHOTS / "round14_details_contact_20261123.jpg"
FONT_CJK = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"

# (文件, 地图, 说明, 原图 1280×720 上的新件中心)
ITEMS = [
    ("round14_c1_a.png", "skyscraper_c1", "红色行李堆 luggage1 + 出租车/长椅", (682, 460)),
    ("round14_c2b_a.png", "skyscraper_c2", "行李箱 luggage2 + 施工桶/邮筒", (622, 410)),
    ("round14_c3f_a.png", "skyscraper_c3", "行李箱 luggage4（yaw 115）+ 垃圾箱/长椅", (590, 325)),
    ("round14_m1_a.png", "metro_c1", "大行李堆 luggage_pile1 + 站台/长椅", (640, 300)),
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
d.text((MARGIN, 18), "第十四批：城市撤离遗留物（4 图 4 件）", font=title_font, fill=(240, 240, 240))
d.text((MARGIN, 52), "c1 红行李堆、c2/c3 行李箱、m1 大行李堆；PVS 未变，4/4 smoke PASS", font=small_font, fill=(170, 170, 170))

for idx, (file, label, desc, center) in enumerate(ITEMS):
    r, c = divmod(idx, COLS)
    x = MARGIN + c * (CELL_W + GAP)
    y = HEADER + r * (CELL_H + LABEL_H + GAP)
    im = Image.open(SHOTS / file).convert("RGB").resize((CELL_W, CELL_H), Image.LANCZOS)
    canvas.paste(im, (x, y))
    # 黄圈标出新道具，坐标按 1280→640 缩放
    cx, cy = center[0] / 2, center[1] / 2
    rx, ry = 34, 26
    d.ellipse([x + cx - rx, y + cy - ry, x + cx + rx, y + cy + ry], outline=(255, 220, 70), width=3)
    bar_y = y + CELL_H
    d.rectangle([x, bar_y, x + CELL_W, bar_y + LABEL_H], fill=(38, 38, 38))
    d.text((x + 8, bar_y + 7), label, font=label_font, fill=(255, 210, 90))
    tw = d.textlength(label, font=label_font)
    d.text((x + tw + 34, bar_y + 8), desc, font=small_font, fill=(225, 225, 225))

d.text((MARGIN, H - 34), "数据见 reports/all_maps_detail_round14_verify_20261123.json；只补视觉道具，不碰几何/PVS/nav/碰撞", font=small_font, fill=(150, 150, 150))

canvas.save(OUT, quality=92)
print(f"[WRITE] {OUT} {canvas.size}")
