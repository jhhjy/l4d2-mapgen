# -*- coding: utf-8 -*-
"""第十七批 4 张验收实拍拼成 2×2 接触表，并圈出新道具。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

SHOTS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\walk_run")
OUT = SHOTS / "round17_details_contact_20261123.jpg"
FONT_CJK = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"

# (文件, 地图, 说明, 原图 1280×720 上的新件中心)
ITEMS = [
    ("round17_c3_a.png", "skyscraper_c3", "三层干涸喷泉 + 白车/垃圾箱", [(790, 330)]),
    ("round17_c1_bench_b.png", "skyscraper_c1", "绿色金属长椅/野餐桌 + 红行李堆", [(1000, 470)]),
    ("round17_i1_flamingo_a.png", "island_c1", "粉色草坪火烈鸟 + 绿睡袋/营火", [(380, 340)]),
    ("round17_wheat_outhouse_a.png", "wheat_c1", "绿色移动旱厕 + 油泵/拖拉机", [(900, 455)]),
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
d.text((MARGIN, 18), "第十七批：城市广场喷泉 + 高楼长椅 + 海岛火烈鸟 + 农场旱厕（4 图 4 件）", font=title_font, fill=(240, 240, 240))
d.text((MARGIN, 52), "c3 喷泉、c1 绿色长椅、i1 粉火烈鸟、wheat 绿色旱厕；只改 ENTITIES", font=small_font, fill=(170, 170, 170))

for idx, (file, label, desc, centers) in enumerate(ITEMS):
    r, c = divmod(idx, COLS)
    x = MARGIN + c * (CELL_W + GAP)
    y = HEADER + r * (CELL_H + LABEL_H + GAP)
    im = Image.open(SHOTS / file).convert("RGB").resize((CELL_W, CELL_H), Image.LANCZOS)
    canvas.paste(im, (x, y))
    # 黄圈标出新道具，坐标按 1280→640 缩放
    for center in centers:
        cx, cy = center[0] / 2, center[1] / 2
        rx, ry = 45, 38
        d.ellipse([x + cx - rx, y + cy - ry, x + cx + rx, y + cy + ry], outline=(255, 220, 70), width=3)
    bar_y = y + CELL_H
    d.rectangle([x, bar_y, x + CELL_W, bar_y + LABEL_H], fill=(38, 38, 38))
    d.text((x + 8, bar_y + 7), label, font=label_font, fill=(255, 210, 90))
    tw = d.textlength(label, font=label_font)
    d.text((x + tw + 34, bar_y + 8), desc, font=small_font, fill=(225, 225, 225))

d.text((MARGIN, H - 34), "黄圈为新道具；数据见 reports/all_maps_detail_round17_verify_20261123.json；不碰几何/PVS/nav/碰撞", font=small_font, fill=(150, 150, 150))

canvas.save(OUT, quality=92)
print(f"[WRITE] {OUT} {canvas.size}")
