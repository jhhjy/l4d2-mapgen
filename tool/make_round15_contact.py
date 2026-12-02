# -*- coding: utf-8 -*-
"""第十五批 4 张验收实拍拼成 2×2 接触表，并圈出新道具。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

SHOTS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\walk_run")
OUT = SHOTS / "round15_details_contact_20261123.jpg"
FONT_CJK = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"

# (文件, 地图, 说明, 原图 1280×720 上的新件中心)
ITEMS = [
    ("round15_i1c_a.png", "island_c1", "绿色双人睡袋 + 营火/烤架/桌椅", (575, 440)),
    ("round15_i2_a.png", "island_c2", "蓝色睡袋 + 桌椅/油桶/警车", (560, 465)),
    ("round15_i3_a.png", "island_c3", "第二只蓝睡袋 + 绿睡袋/警车/营地", (755, 525)),
    ("round15_wheat_a.png", "wheat_c1", "绿色拖拉机 + 谷仓/筒仓/草垛", (625, 440)),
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
d.text((MARGIN, 18), "第十五批：海岛营地睡眠区 + 麦田拖拉机（4 图 4 件）", font=title_font, fill=(240, 240, 240))
d.text((MARGIN, 52), "i1/i2 新增睡袋、i3 第二只睡袋、wheat 停一辆绿色拖拉机；只改 ENTITIES", font=small_font, fill=(170, 170, 170))

for idx, (file, label, desc, center) in enumerate(ITEMS):
    r, c = divmod(idx, COLS)
    x = MARGIN + c * (CELL_W + GAP)
    y = HEADER + r * (CELL_H + LABEL_H + GAP)
    im = Image.open(SHOTS / file).convert("RGB").resize((CELL_W, CELL_H), Image.LANCZOS)
    canvas.paste(im, (x, y))
    # 黄圈标出新道具，坐标按 1280→640 缩放
    cx, cy = center[0] / 2, center[1] / 2
    rx, ry = 38, 30
    d.ellipse([x + cx - rx, y + cy - ry, x + cx + rx, y + cy + ry], outline=(255, 220, 70), width=3)
    bar_y = y + CELL_H
    d.rectangle([x, bar_y, x + CELL_W, bar_y + LABEL_H], fill=(38, 38, 38))
    d.text((x + 8, bar_y + 7), label, font=label_font, fill=(255, 210, 90))
    tw = d.textlength(label, font=label_font)
    d.text((x + tw + 34, bar_y + 8), desc, font=small_font, fill=(225, 225, 225))

d.text((MARGIN, H - 34), "黄圈为新道具；数据见 reports/all_maps_detail_round15_verify_20261123.json；不碰几何/PVS/nav/碰撞", font=small_font, fill=(150, 150, 150))

canvas.save(OUT, quality=92)
print(f"[WRITE] {OUT} {canvas.size}")
