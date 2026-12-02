# -*- coding: utf-8 -*-
"""第60轮：生成麦秆色/枯草地面候选贴图（不覆盖正式文件）。"""
from pathlib import Path
from PIL import Image, ImageEnhance
from srctools.vpk import VPK
from srctools.vtf import VTF

ROOT=Path(__file__).resolve().parent.parent
REF=ROOT/"references/r60_materials"
OUT=ROOT/"tool/generated/r60"
OUT.mkdir(parents=True,exist_ok=True)
REF.mkdir(parents=True,exist_ok=True)

# 取出原始麦子 VTF
vp=VPK(ROOT/"maps/overgrowth_assets.vpk")
data=vp["materials/models/props_foliage/wheatfield01.vtf"].read()
if not (REF/"wheatfield01.vtf").exists():
    (REF/"wheatfield01.vtf").write_bytes(data)

OPEN_FILES=[]
def load_pil(path):
    # 保留文件句柄：srctools.vtf 保存低清 mipmap 时需要回读源文件
    f=open(path,"rb")
    OPEN_FILES.append(f)
    vtf=VTF.read(f)
    return vtf, vtf.get(mipmap=0).to_PIL().convert("RGBA")

def save_vtf(vtf,pil,path):
    rgba=pil.convert("RGBA")
    vtf.get(mipmap=0).copy_from(rgba.tobytes(), vtf.format)
    vtf.compute_mipmaps()
    with open(path,"wb") as f:
        vtf.save(f)
    print("saved",path,path.stat().st_size)

wvtf,wim=load_pil(REF/"wheatfield01.vtf")
ground_vtf_path=ROOT/"tool/generated/materials/wheat/ground_drygrass.vtf"
gvtf,gim=load_pil(ground_vtf_path)

variants={
 "A_s080_b106":(0.80,1.06,1.00),
 "B_s070_b108":(0.70,1.08,1.02),
 "C_s060_b110":(0.60,1.10,1.03),
}
for tag,(sat,bri,con) in variants.items():
    wi=ImageEnhance.Color(wim).enhance(sat)
    wi=ImageEnhance.Brightness(wi).enhance(bri)
    wi=ImageEnhance.Contrast(wi).enhance(con)
    gi=ImageEnhance.Color(gim).enhance(sat)
    gi=ImageEnhance.Brightness(gi).enhance(bri)
    gi=ImageEnhance.Contrast(gi).enhance(con)
    wdir=OUT/tag/"materials/models/props_foliage"; wdir.mkdir(parents=True,exist_ok=True)
    gdir=OUT/tag/"materials/wheat"; gdir.mkdir(parents=True,exist_ok=True)
    save_vtf(wvtf,wi,wdir/"wheatfield01.vtf")
    save_vtf(gvtf,gi,gdir/"ground_drygrass.vtf")
    wi.save(wdir/"wheatfield01_preview.png")
    gi.save(gdir/"ground_drygrass_preview.png")

# 对比图：原图 / A / B / C + 地面
def thumb(im,size=(420,420)):
    return im.convert("RGB").resize(size,Image.Resampling.LANCZOS)
rows=[("原麦子",wim),("A s0.80",Image.open(OUT/"A_s080_b106/materials/models/props_foliage/wheatfield01_preview.png")),("B s0.70",Image.open(OUT/"B_s070_b108/materials/models/props_foliage/wheatfield01_preview.png")),("C s0.60",Image.open(OUT/"C_s060_b110/materials/models/props_foliage/wheatfield01_preview.png"))]
sheet=Image.new("RGB",(420*4,420+30),(20,20,20))
from PIL import ImageDraw
d=ImageDraw.Draw(sheet)
for i,(label,im) in enumerate(rows):
    sheet.paste(thumb(im),(420*i,30))
    d.text((420*i+10,8),label,fill=(240,240,240))
sheet.save(ROOT/"reports/walk_run/r60_wheat_tint_candidates.jpg",quality=92)
grows=[("原地面",gim),("A",Image.open(OUT/"A_s080_b106/materials/wheat/ground_drygrass_preview.png")),("B",Image.open(OUT/"B_s070_b108/materials/wheat/ground_drygrass_preview.png")),("C",Image.open(OUT/"C_s060_b110/materials/wheat/ground_drygrass_preview.png"))]
gs=Image.new("RGB",(420*4,450),(20,20,20)); d=ImageDraw.Draw(gs)
for i,(label,im) in enumerate(grows):
    gs.paste(thumb(im),(420*i,30)); d.text((420*i+10,8),"地面 "+label,fill=(240,240,240))
gs.save(ROOT/"reports/walk_run/r60_ground_tint_candidates.jpg",quality=92)
print("done")
