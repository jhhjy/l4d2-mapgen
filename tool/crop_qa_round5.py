# -*- coding: utf-8 -*-
"""裁剪第五批八张实拍的道具近景，供视觉体检。"""
from pathlib import Path
from PIL import Image

BASE = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\walk_run")
CROPS = {
    "qa_m1": ("m1_round5b_a.png", (500, 330, 850, 560)),
    "qa_m2": ("m2_round5d_a.png", (600, 400, 1180, 620)),
    "qa_m3": ("m3_round5b_a.png", (500, 380, 780, 560)),
    "qa_i1": ("i1_round5_a.png", (480, 360, 790, 510)),
    "qa_i2": ("i2_round5_a.png", (500, 390, 820, 510)),
    "qa_i3": ("i3_round5b_a.png", (350, 290, 860, 480)),
    "qa_maze": ("maze_round5_a.png", (500, 330, 820, 470)),
    "qa_wheat": ("wheat_round5_a.png", (460, 300, 830, 480)),
}

for name, (src, box) in CROPS.items():
    im = Image.open(BASE / src)
    crop = im.crop(box)
    crop = crop.resize((crop.width * 3, crop.height * 3))
    crop.save(BASE / f"{name}.jpg", quality=93)
    print(name, crop.size)
