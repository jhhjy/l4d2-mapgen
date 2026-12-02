# 从原版米黄沙袋贴图生成金黄沙袋 VTF（标准 7.2 格式，避免引擎读头失败）
from PIL import Image, ImageEnhance
from srctools.vtf import VTF
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'reports', 'tex_probe', 'sandbags_nobump.png')
OUT = os.path.join(ROOT, 'maps', '_ascent_assets', 'materials', 'maze_ascent', 'sandbags_yellow.vtf')

img = Image.open(SRC).convert('RGBA')
# 原图偏米白；这次降饱和、压蓝，往沙土黄推，避免夜里变成荧光柠檬黄
px = img.load()
for y in range(img.height):
    for x in range(img.width):
        r, g, b, a = px[x, y]
        r = min(255, int(r * 1.20 + 6))
        g = min(255, int(g * 1.14 + 4))
        b = min(255, int(b * 0.76 + 10))
        px[x, y] = (r, g, b, a)
img = ImageEnhance.Color(img).enhance(0.98)
img = ImageEnhance.Contrast(img).enhance(1.06)

vtf = VTF(img.width, img.height, version=(7, 2))
vtf._frames[(0, 0, 0)].copy_from(img.tobytes())
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'wb') as f:
    vtf.save(f, version=(7, 2))
print('written', OUT, os.path.getsize(OUT), img.size)
