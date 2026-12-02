# -*- coding: utf-8 -*-
"""第二轮 4 图细节实拍接触表：两列四行，带中文标签。"""
from PIL import Image, ImageDraw, ImageFont

ROOT = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\walk_run"
ITEMS = [
    ("c2 广场垃圾箱", "c2_round2_a.png"),
    ("c2 广场垃圾箱侧角", "c2_round2_b.png"),
    ("c3 广场垃圾箱", "c3_round2_a.png"),
    ("c3 广场垃圾箱侧角", "c3_round2_b.png"),
    ("迷宫走廊纸箱 1", "maze_round2_after_a.png"),
    ("迷宫走廊纸箱 2", "maze_round2_after_b.png"),
    ("海岛 c3 海岸轮胎", "i3_round2_a.png"),
    ("海岛 c3 海岸轮胎远景", "i3_round2_b.png"),
]
CW, CH, LABEL = 640, 360, 36
COLS, ROWS = 2, 4
sheet = Image.new("RGB", (CW * COLS, (CH + LABEL) * ROWS), (20, 20, 20))
draw = ImageDraw.Draw(sheet)
# 用微软雅黑渲染中文标签，避免默认字体出现方块。
font = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 22)

for idx, (label, name) in enumerate(ITEMS):
    row, col = divmod(idx, COLS)
    im = Image.open(fr"{ROOT}\{name}").convert("RGB").resize((CW, CH))
    x, y = col * CW, row * (CH + LABEL)
    sheet.paste(im, (x, y))
    draw.rectangle([x, y + CH, x + CW, y + CH + LABEL], fill=(28, 28, 28))
    draw.text((x + 12, y + CH + 7), label, fill=(240, 240, 240), font=font)

out = fr"{ROOT}\round2_details_contact_20261122.jpg"
sheet.save(out, quality=88)
print(out)
