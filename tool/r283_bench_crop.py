# -*- coding: utf-8 -*-
"""R283 附查：裁切 metro_c3 截图中的长椅区域并放大，判断是否贴地/穿模。"""
from pathlib import Path
from PIL import Image

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
SRC = ROOT / "reports" / "r283b_metro_c3_smoke.png"
OUT = ROOT / "reports" / "r283b_metro_c3_bench_crop.png"

img = Image.open(SRC)
# 长椅大致在画面中左：x 280-800, y 90-620
box = (280, 90, 800, 620)
crop = img.crop(box)
# 放大 2 倍，便于看清接地点
crop = crop.resize((crop.width * 2, crop.height * 2), Image.LANCZOS)
crop.save(OUT)
print("SRC", img.size, "->", OUT.name, crop.size, OUT.stat().st_size, "B")
