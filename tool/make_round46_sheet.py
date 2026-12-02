"""生成第46轮全地图视觉统一的改前/改后对比 contact sheet。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OUT = ROOT / "reports" / "round46_visual_contact_sheet.jpg"

PAIRS = [
    ("城市 c1：改前（旧橙色天空）", "reports/walk_run/r43sky2_skyscraper_c1_a.png"),
    ("城市 c1：改后（mz_city_dusk）", "reports/walk_run/vsky6_b_bags.png"),
    ("海岛 c1：改前（旧棕色天空）", "reports/walk_run/visland_a_street.png"),
    ("海岛 c1：改后（mz_island_day）", "reports/walk_run/visland5_a_street.png"),
    ("麦田 c1：原版（保留 predawn 天空）", "reports/walk_run/vworig_a_road.png"),
    ("麦田 c1：加暖雾后（天空不变）", "reports/walk_run/vwheatview2_a_road.png"),
    ("迷宫：修复实体后实拍", "reports/walk_run/vmaze3_a_corridor.png"),
    ("地铁 c1：加深雾距后实拍", "reports/walk_run/vmetro_a_street.png"),
]

FONT_PATH = r"C:\Windows\Fonts\msyh.ttc"
W = 640
LABEL_H = 38
HEADER_H = 70
COLS = 2
ROWS = (len(PAIRS) + 1) // 2
CELL_H = 360 + LABEL_H

font = ImageFont.truetype(FONT_PATH, 22)
small = ImageFont.truetype(FONT_PATH, 16)
header_font = ImageFont.truetype(FONT_PATH, 30)

canvas = Image.new("RGB", (W * COLS, HEADER_H + CELL_H * ROWS), (24, 26, 32))
d = ImageDraw.Draw(canvas)
d.text((24, 18), "第46轮 全地图视觉统一：改前 / 改后", font=header_font, fill=(240, 240, 245))

for i, (label, rel) in enumerate(PAIRS):
    col, row = i % COLS, i // COLS
    x, y = col * W, HEADER_H + row * CELL_H
    img = Image.open(ROOT / rel).convert("RGB")
    img.thumbnail((W - 16, 360 - 8))
    canvas.paste(img, (x + 8, y + 4))
    d.rectangle((x + 4, y + 2, x + W - 4, y + CELL_H - 4), outline=(70, 74, 86))
    d.text((x + 12, y + 364), label, font=small, fill=(210, 214, 224))

canvas.save(OUT, quality=92)
print(OUT, canvas.size)
