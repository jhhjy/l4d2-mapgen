"""生成城市灰色沥青贴图（512x512）。
- 深灰底 + 骨料颗粒 + 细短裂缝 + 少量补丁，不画贯穿全图的大直线。
- 直接输出 VTF + VMT 到游戏 materials/coord2map，供 VMF 引用。
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from srctools.vtf import VTF, ImageFormats

GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
OUT = GAME / "materials" / "coord2map"
SIZE = 512
rng = np.random.default_rng(20261127)

OUT.mkdir(parents=True, exist_ok=True)

# 1) 低频斑块：让沥青不是死板纯色
low = rng.normal(0, 1, (SIZE, SIZE)).astype(np.float32)
low_img = Image.fromarray(((low - low.min()) / (low.max() - low.min()) * 255).astype(np.uint8))
low = np.array(low_img.filter(ImageFilter.GaussianBlur(26)), dtype=np.float32)
low = (low - low.min()) / max(1, low.max() - low.min()) * 2 - 1

# 2) 高频细砂
grain = rng.normal(0, 1, (SIZE, SIZE)).astype(np.float32)
base = 55 + low * 4 + grain * 2.5

arr = np.dstack([base - 1, base + 1, base + 4]).clip(0, 255).astype(np.uint8)
img = Image.fromarray(arr, "RGB").convert("RGBA")
draw = ImageDraw.Draw(img)

# 3) 骨料：浅色碎石点 + 深色小坑，尺寸 1~3 px
for _ in range(0):
    x, y = rng.integers(0, SIZE, 2)
    rad = int(rng.integers(1, 3))
    if rng.random() < 0.55:
        c = int(rng.integers(78, 108))
    else:
        c = int(rng.integers(34, 50))
    draw.ellipse([x, y, x + rad, y + rad], fill=(c, c, c + 2, 255))

# 4) 细短裂缝：只在局部小范围内折线，不跨图
for _ in range(30):
    x, y = rng.integers(0, SIZE, 2)
    pts = [(int(x), int(y))]
    for _ in range(rng.integers(2, 5)):
        x += int(rng.integers(-18, 19))
        y += int(rng.integers(-18, 19))
        pts.append((int(x), int(y)))
    draw.line(pts, fill=(12, 13, 16, 255), width=1)

# 5) 少量沥青补丁：小块、低对比，不要大黑块
for _ in range(0):
    x, y = rng.integers(0, SIZE, 2)
    w, h = rng.integers(18, 46, 2)
    shade = int(rng.integers(46, 54))
    draw.rounded_rectangle([x, y, x + w, y + h], radius=4, fill=(shade, shade + 2, shade + 4, 255))

img = img.filter(ImageFilter.GaussianBlur(0.45))
arr2 = np.array(img.convert("RGB")).astype(np.float32)
arr2 += rng.normal(0, 1.6, arr2.shape)
img = Image.fromarray(arr2.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")

vtf = VTF(SIZE, SIZE, version=(7, 4), fmt=ImageFormats.DXT1)
frame = vtf.get()
frame.copy_from(img.tobytes(), ImageFormats.RGBA8888)
vtf.compute_mipmaps()
with (OUT / "city_asphalt_plain.vtf").open("wb") as f:
    vtf.save(f)

(OUT / "city_asphalt_plain.vmt").write_text(
    'LightmappedGeneric\n{\n'
    '\t$basetexture "coord2map/city_asphalt_plain"\n'
    '\t$surfaceprop concrete\n'
    '\t"%keywords" l4d2\n'
    '}\n', encoding="ascii")

img.convert("RGB").save(OUT / "city_asphalt_plain_preview.png")
print("saved", OUT / "city_asphalt_plain.vtf", (OUT / "city_asphalt_plain.vtf").stat().st_size)








