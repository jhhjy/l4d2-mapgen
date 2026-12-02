from PIL import Image, ImageDraw, ImageFont
from srctools import vtf
import os
out = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\vgui\maps"
os.makedirs(out, exist_ok=True)
img = Image.new("RGBA", (512, 256), (18, 24, 34, 255))
d = ImageDraw.Draw(img)
try:
    f = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 64); s = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 28)
except Exception:
    f = ImageFont.load_default(); s = f
d.rectangle([0,0,512,14], fill=(200,40,40,255))
d.text((28,60), "XIAN 8548", font=f, fill=(245,248,255,255))
d.text((30,150), "coord2map ? night rain city", font=s, fill=(170,195,220,255))
tex=vtf.VTF(512,256,fmt=vtf.ImageFormats.RGBA8888); fr=tex.get(); px=img.load()
for y in range(256):
    for x in range(512):
        r,g,b,a=px[x,y]; fr[x,y]=vtf.Pixel(r,g,b,a)
with open(os.path.join(out,"xian_8548.vtf"),"wb") as fh: tex.save(fh)
open(os.path.join(out,"xian_8548.vmt"),"w").write('"UnlitGeneric"\n{\n "$basetexture" "vgui/maps/xian_8548"\n "$translucent" "1"\n}\n')
print("thumb ok")
