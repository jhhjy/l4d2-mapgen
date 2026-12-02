from PIL import Image, ImageDraw, ImageFont
from srctools import vtf
import os
base = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\_signstage\materials\coord2map"
f = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 34)
for i in range(1, 13):
    floor = (i - 1) // 4 + 1
    num = (i - 1) % 4 + 1
    txt = f"{floor}F-{num:02d}"
    img = Image.new("RGBA", (128, 64), (24, 30, 40, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([0,0,128,5], fill=(210,40,40,255))
    d.text((10,16), txt, font=f, fill=(240,245,255,255))
    tex=vtf.VTF(128,64,fmt=vtf.ImageFormats.RGBA8888, version=(7, 4)); fr=tex.get(); px=img.load()
    for y in range(64):
        for x in range(128):
            r,g,b,a=px[x,y]; fr[x,y]=vtf.Pixel(r,g,b,a)
    name=f"door_plate_{i:02d}"
    with open(os.path.join(base,name+".vtf"),"wb") as fp: tex.save(fp)
    open(os.path.join(base,name+".vmt"),"w").write('"UnlitGeneric"\n{\n    "$basetexture" "coord2map/%s"\n    "$translucent" "1"\n}\n' % name)
print("plates ok")

