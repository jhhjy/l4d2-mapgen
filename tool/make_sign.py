from PIL import Image, ImageDraw, ImageFont
import os, sys
out = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\_signstage\materials\coord2map"
os.makedirs(out, exist_ok=True)
img = Image.new("RGBA", (512, 128), (12, 18, 28, 255))
d = ImageDraw.Draw(img)
try:
    font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 54)
    small = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 28)
except Exception:
    font = ImageFont.load_default(); small = font
d.rectangle([0, 0, 512, 10], fill=(210, 40, 40, 255))
d.text((24, 28), "XIAN STATION", font=font, fill=(245, 248, 255, 255))
d.text((26, 92), "Line 2  ·  Next: Bell Tower", font=small, fill=(170, 190, 210, 255))
img.save(os.path.join(out, "station_sign.tga"))
print("saved", os.path.join(out, "station_sign.tga"))

