# -*- coding: utf-8 -*-
"""R232 近景裁切：放大沙地上的平放轮胎。"""
from pathlib import Path
from PIL import Image
root = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports")
src = Image.open(root / "r232_island_c2_tire_closeup3.png").convert("RGB")
box = (535, 505, 745, 655)
crop = src.crop(box).resize(((box[2]-box[0])*4, (box[3]-box[1])*4), Image.LANCZOS)
crop.save(root / "r232_island_c2_tire_closeup3_crop.png")
print("CROP", crop.size)
