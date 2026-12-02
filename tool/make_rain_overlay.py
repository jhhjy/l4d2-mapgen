from PIL import Image, ImageDraw
from srctools import vtf
import os, random
out = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\generated\materials\coord2map"
os.makedirs(out, exist_ok=True)
random.seed(42)
img = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
for _ in range(220):
    x = random.randint(-100, 600)
    y = random.randint(-100, 600)
    leng = random.randint(40, 120)
    alpha = random.randint(40, 120)
    d.line([(x, y), (x - 12, y + leng)], fill=(190, 210, 235, alpha), width=random.choice([1, 1, 2]))
tex = vtf.VTF(512, 512, version=(7, 4), fmt=vtf.ImageFormats.RGBA8888)
fr = tex.get(); px = img.load()
for y in range(512):
    for x in range(512):
        r, g, b, a = px[x, y]
        fr[x, y] = vtf.Pixel(r, g, b, a)
tex.compute_mipmaps()
with open(os.path.join(out, "rain_overlay.vtf"), "wb") as f:
    tex.save(f)
open(os.path.join(out, "rain_overlay.vmt"), "w").write('"UnlitGeneric"\n{\n "$basetexture" "coord2map/rain_overlay"\n "$translucent" "1"\n "$vertexalpha" "1"\n "$vertexcolor" "1"\n}\n')
print("rain overlay ok")
