# -*- coding: utf-8 -*-
"""第三轮接触表：c2/c3 垃圾箱挪到楼边后的实拍。"""
from PIL import Image, ImageDraw, ImageFont

ROOT = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\walk_run"
ITEMS = [
    ("c2 垃圾箱新位置·沿楼", "c2_round3_a.png"),
    ("c2 垃圾箱新位置·斜看", "c2_round3_b.png"),
    ("c3 垃圾箱新位置·沿楼", "c3_round3_a.png"),
    ("c3 垃圾箱新位置·斜看", "c3_round3_b.png"),
]
CW, CH, LABEL = 640, 360, 36
COLS, ROWS = 2, 2
sheet = Image.new("RGB", (CW * COLS, (CH + LABEL) * ROWS), (20, 20, 20))
draw = ImageDraw.Draw(sheet)
font = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 22)

for idx, (label, name) in enumerate(ITEMS):
    row, col = divmod(idx, COLS)
    im = Image.open(fr"{ROOT}\{name}").convert("RGB").resize((CW, CH))
    x, y = col * CW, row * (CH + LABEL)
    sheet.paste(im, (x, y))
    draw.rectangle([x, y + CH, x + CW, y + CH + LABEL], fill=(28, 28, 28))
    draw.text((x + 12, y + CH + 7), label, fill=(240, 240, 240), font=font)

out = fr"{ROOT}\round3_dumpster_move_contact_20261122.jpg"
sheet.save(out, quality=88)
print(out)
