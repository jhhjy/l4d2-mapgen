# -*- coding: utf-8 -*-
"""把细节实拍拼成一张 3×3 接触表，便于快速目视。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

SHOTS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\walk_run")
items = [
    ("c1_details_a.png", "c1: trash + taxi"),
    ("c2_details_a.png", "c2: taxi"),
    ("c2_details_b.png", "c2: street props"),
    ("c3_details_a.png", "c3: hatchback"),
    ("c3_details_b.png", "c3: hatchback + taxi"),
    ("maze_details_a.png", "maze: corridor props"),
    ("i1_details_a.png", "island c1: crate"),
    ("wheat_details_a.png", "wheat: hay bale"),
    ("wheat_details_b.png", "wheat: field / truck"),
]
tile_w, tile_h = 640, 360
label_h = 26
sheet = Image.new("RGB", (tile_w * 3, (tile_h + label_h) * 3), (18, 18, 18))
font = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 16)
draw = ImageDraw.Draw(sheet)
for idx, (name, label) in enumerate(items):
    img = Image.open(SHOTS / name).convert("RGB").resize((tile_w, tile_h))
    x = (idx % 3) * tile_w
    y = (idx // 3) * (tile_h + label_h)
    sheet.paste(img, (x, y))
    draw.text((x + 8, y + tile_h + 4), label, fill=(235, 235, 235), font=font)
out = SHOTS / "details_contact_20261122.jpg"
sheet.save(out, quality=90)
print(out, out.stat().st_size)
