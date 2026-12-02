# -*- coding: utf-8 -*-
"""裁切并放大验收图局部，便于确认小道具。"""
import sys
from pathlib import Path

from PIL import Image

src = Path(sys.argv[1])
out = Path(sys.argv[2])
box = tuple(int(v) for v in sys.argv[3:7])
scale = float(sys.argv[7]) if len(sys.argv) > 7 else 2.0

im = Image.open(src)
crop = im.crop(box)
crop = crop.resize((int(crop.width * scale), int(crop.height * scale)), Image.LANCZOS)
crop.save(out)
print(f"[WRITE] {out} {crop.size}")
