# -*- coding: utf-8 -*-
"""单独裁剪 m3/i3 的塑料箱，避开尸体与垃圾堆区域。"""
from pathlib import Path
from PIL import Image

BASE = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\walk_run")
CROPS = {
    "qa_m3_crate": ("m3_round5b_a.png", (560, 410, 700, 500)),
    "qa_i3_crate": ("i3_round5b_a.png", (750, 330, 880, 440)),
}
for name, (src, box) in CROPS.items():
    im = Image.open(BASE / src)
    crop = im.crop(box)
    crop = crop.resize((crop.width * 4, crop.height * 4))
    crop.save(BASE / f"{name}.jpg", quality=93)
    print(name, crop.size)
