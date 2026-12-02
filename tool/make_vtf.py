from PIL import Image
from srctools import vtf
import os
base = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\_signstage\materials\coord2map"
img = Image.open(os.path.join(base, "station_sign.tga")).convert("RGBA")
w, h = img.size
vtf_img = vtf.VTF(w, h, fmt=vtf.ImageFormats.RGBA8888)
frame = vtf_img.get()
px = img.load()
for y in range(h):
    for x in range(w):
        r, g, b, a = px[x, y]
        frame[x, y] = vtf.Pixel(r, g, b, a)
with open(os.path.join(base, "station_sign.vtf"), "wb") as f:
    vtf_img.save(f)
print("saved vtf", os.path.getsize(os.path.join(base, "station_sign.vtf")))
