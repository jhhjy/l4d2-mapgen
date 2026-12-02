# -*- coding: utf-8 -*-
"""第二十九批细节裁切：m2 行李堆用南侧环境帧裁出完整堆叠，m3 拖把桶避开底部队友。"""
from pathlib import Path

from PIL import Image

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
WALK = ROOT / "reports" / "walk_run"

# (源图, 输出图, 裁切框)
CROPS = [
    ("round29_m2_luggage_c_a.png", "round29_m2_luggage_detail.png", (350, 100, 1000, 560)),
    ("round29_m3_mopbucket_south_b.png", "round29_m3_mopbucket_detail_crop.png", (330, 140, 970, 560)),
]

for src_name, out_name, box in CROPS:
    src = Image.open(WALK / src_name).convert("RGB")
    crop = src.crop(box)
    crop.save(WALK / out_name, optimize=True)
    print(out_name, crop.size)
