from PIL import Image, ImageDraw
from srctools import vtf
import os, random
out = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\generated\materials\coord2map"
os.makedirs(out, exist_ok=True)
random.seed(7)
S = 1024
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
# 更密、更细、更短的雨丝
for _ in range(1500):
    x = random.randint(-200, S + 200)
    y = random.randint(-200, S + 200)
    leng = random.randint(28, 90)
    alpha = random.randint(25, 75)
    d.line([(x, y), (x - 7, y + leng)], fill=(185, 205, 230, alpha), width=1)
tex = vtf.VTF(S, S, version=(7, 4), fmt=vtf.ImageFormats.RGBA8888)
fr = tex.get(); px = img.load()
for y in range(S):
    for x in range(S):
        r, g, b, a = px[x, y]
        fr[x, y] = vtf.Pixel(r, g, b, a)
tex.compute_mipmaps()
with open(os.path.join(out, "rain_overlay.vtf"), "wb") as f:
    tex.save(f)
print("dense rain overlay ok")
