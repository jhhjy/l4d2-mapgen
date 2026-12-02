from PIL import Image, ImageDraw, ImageFont
from srctools import vtf
import os

src = "maps/chengdu_fs2.png"
out = "tool/thumb_template.vtf"
img = Image.open(src).convert("RGBA")
# 裁成方形并缩放到 512
w, h = img.size
side = min(w, h)
img = img.crop(((w - side) // 2, (h - side) // 2, (w + side) // 2, (h + side) // 2)).resize((512, 512), Image.LANCZOS)
# 压暗 + 底部标题
ov = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
d = ImageDraw.Draw(ov)
d.rectangle([0, 390, 512, 512], fill=(0, 0, 0, 160))
try:
    font = ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc", 34)
except Exception:
    font = ImageFont.load_default()
d.text((18, 420), "coordinate2map", font=font, fill=(230, 240, 255, 255))
img = Image.alpha_composite(img, ov)
tex = vtf.VTF(512, 512, version=(7, 4), fmt=vtf.ImageFormats.RGBA8888)
fr = tex.get()
px = img.load()
for y in range(512):
    for x in range(512):
        r, g, b, a = px[x, y]
        fr[x, y] = vtf.Pixel(r, g, b, a)
tex.compute_mipmaps()
with open(out, "wb") as f:
    tex.save(f)
print("thumbnail ok", os.path.getsize(out))
