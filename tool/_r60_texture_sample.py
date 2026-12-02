from srctools.vtf import VTF
from PIL import Image
from pathlib import Path
with open("references/r60_materials/wheatfield01.vtf","rb") as f:
 vtf=VTF.read(f)
 im=vtf.get(mipmap=0).to_PIL()
 print(im.mode,im.size)
 im.save("references/r60_materials/wheatfield01.png")
 rgba=im.convert("RGBA")
 px=list(rgba.getdata())
 opaque=[p for p in px if p[3]>128]
 avg=tuple(sum(p[i] for p in opaque)/len(opaque) for i in range(3))
 print("opaque",len(opaque),"avg",avg)
for name in ["MAIN_26p6min.jpg","MAIN_2p4min.jpg"]:
 p=Path("references/bili/deep_frames")/name
 if p.exists():
  r=Image.open(p).convert("RGB")
  print(name,r.size)
