# -*- coding: utf-8 -*-
"""R232 终拍裁切：放大砂地中央，检查轮胎是否可见。"""
from pathlib import Path
from PIL import Image
root = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports")
src = Image.open(root / "r232_island_c2_tire_final.png").convert("RGB")
box = (480, 260, 860, 540)
crop = src.crop(box).resize(((box[2]-box[0])*3, (box[3]-box[1])*3), Image.LANCZOS)
crop.save(root / "r232_island_c2_tire_final_crop.png")
print("CROP", crop.size)
