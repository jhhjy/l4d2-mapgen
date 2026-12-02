from PIL import Image, ImageDraw, ImageFont
from srctools import vtf
import os

base = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\_signstage\materials\coord2map"
os.makedirs(base, exist_ok=True)

def save_vtf(name, img):
    img = img.convert("RGBA")
    w, h = img.size
    tex = vtf.VTF(w, h, fmt=vtf.ImageFormats.RGBA8888)
    frame = tex.get()
    px = img.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            frame[x, y] = vtf.Pixel(r, g, b, a)
    with open(os.path.join(base, name + ".vtf"), "wb") as f:
        tex.save(f)
    print("vtf", name, os.path.getsize(os.path.join(base, name + ".vtf")))

try:
    font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 46)
    small = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 24)
except Exception:
    font = ImageFont.load_default(); small = font

# 线路图
m = Image.new("RGBA", (512, 256), (14, 19, 28, 255))
d = ImageDraw.Draw(m)
d.rectangle([0, 0, 512, 8], fill=(210, 40, 40, 255))
d.text((20, 18), "XIAN METRO  LINE 2", font=small, fill=(220, 230, 245, 255))
d.line([(40, 130), (472, 130)], fill=(210, 40, 40, 255), width=10)
for i, name in enumerate(["Bell Tower", "Xian Station", "City Hall"]):
    x = 80 + i * 176
    d.ellipse([x - 12, 118, x + 12, 142], fill=(245, 248, 255, 255), outline=(210, 40, 40, 255), width=4)
    d.text((x - 56, 160), name, font=small, fill=(200, 215, 235, 255))
save_vtf("line_map", m)

# 出口牌
e = Image.new("RGBA", (256, 128), (12, 80, 46, 255))
d = ImageDraw.Draw(e)
d.rectangle([0, 0, 256, 6], fill=(240, 245, 250, 255))
d.text((18, 28), "EXIT  A", font=font, fill=(245, 255, 248, 255))
d.text((18, 84), "Xian Station", font=small, fill=(190, 235, 205, 255))
save_vtf("exit_sign", e)
