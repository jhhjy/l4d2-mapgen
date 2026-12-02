# -*- coding: utf-8 -*-
"""R88 15 图总览拼图：每张 320x180，5 列 3 行。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OUT = ROOT / "reports" / "r88_allmaps" / "_contact.png"
OUT.parent.mkdir(parents=True, exist_ok=True)

ITEMS = [
    ("island_c1", ROOT / "reports/r88_island_c1.png"),
    ("island_c2", ROOT / "reports/r88_island_c2.png"),
    ("island_c3", ROOT / "reports/r88_island_c3.png"),
    ("wheat_c1", ROOT / "reports/r87_allmaps/wheat_c1_final.png"),
    ("wheat_c2", ROOT / "reports/r88_weather_vscript_final.png"),
    ("wheat_c3", ROOT / "reports/r87_allmaps/wheat_c3_scene_final2.png"),
    ("maze_alone", ROOT / "reports/r87_allmaps/maze_alone_spawn_after.png"),
    ("maze_c2", ROOT / "reports/r88_maze_c2_no_screen_rain3.png"),
    ("maze_c3", ROOT / "reports/r87_allmaps/maze_c3_spawn_final.png"),
    ("metro_c1", ROOT / "reports/r87_allmaps/metro_c1_spawn_after.png"),
    ("metro_c2", ROOT / "reports/r87_allmaps/metro_c2_spawn_final.png"),
    ("metro_c3", ROOT / "reports/r87_allmaps/metro_c3_spawn_final.png"),
    ("skyscraper_c1", ROOT / "reports/r87_allmaps/skyscraper_c1_r87_after.png"),
    ("skyscraper_c2", ROOT / "reports/r87_allmaps/skyscraper_c2_scene_final.png"),
    ("skyscraper_c3", ROOT / "reports/r87_allmaps/skyscraper_c3_scene_final.png"),
]

W, H, LABEL = 320, 180, 26
COLS, ROWS = 5, 3
canvas = Image.new("RGB", (W * COLS, (H + LABEL) * ROWS + 44), (18, 20, 24))
draw = ImageDraw.Draw(canvas)
try:
    font_title = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 24)
    font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 16)
except Exception:
    font_title = ImageFont.load_default()
    font = ImageFont.load_default()
draw.text((12, 10), "R88  /  15 MAP CAMPAIGN OVERVIEW", fill=(230, 235, 245), font=font_title)

for idx, (name, path) in enumerate(ITEMS):
    r, c = divmod(idx, COLS)
    x, y = c * W, 44 + r * (H + LABEL)
    try:
        im = Image.open(path).convert("RGB")
        im = im.crop((0, 55, im.width, im.height - 35))
        im.thumbnail((W - 8, H - 8), Image.LANCZOS)
        px = x + (W - im.width) // 2
        py = y + (H - im.height) // 2
        canvas.paste(im, (px, py))
    except Exception as exc:
        draw.text((x + 8, y + 60), f"MISSING {name}: {exc}", fill=(255, 120, 120), font=font)
    draw.rectangle([x, y + H, x + W, y + H + LABEL], fill=(30, 34, 42))
    draw.text((x + 8, y + H + 4), name, fill=(210, 220, 235), font=font)

canvas.save(OUT, optimize=True)
print(OUT, canvas.size, OUT.stat().st_size)

