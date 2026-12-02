from PIL import Image, ImageDraw, ImageFont
from srctools import vtf
import os
base = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\_signstage\materials\coord2map"
img = Image.new("RGBA", (128, 64), (24, 30, 40, 255))
d = ImageDraw.Draw(img)
f = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 34)
d.rectangle([0,0,128,5], fill=(210,40,40,255))
d.text((12,16), "3F-01", font=f, fill=(240,245,255,255))
w,h=img.size
tex=vtf.VTF(w,h,fmt=vtf.ImageFormats.RGBA8888, version=(7, 4)); fr=tex.get(); px=img.load()
for y in range(h):
 for x in range(w):
  r,g,b,a=px[x,y]; fr[x,y]=vtf.Pixel(r,g,b,a)
with open(os.path.join(base,"door_plate.vtf"),"wb") as f: tex.save(f)
print("ok")

