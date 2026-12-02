from PIL import Image
from pathlib import Path
for tag in ("A_s080_b106","B_s070_b108","C_s060_b110"):
 for mat,path in [("麦","tool/generated/r60/%s/materials/models/props_foliage/wheatfield01_preview.png"%tag),("地","tool/generated/r60/%s/materials/wheat/ground_drygrass_preview.png"%tag)]:
  im=Image.open(path).convert("RGBA"); px=list(im.getdata()); op=[p for p in px if p[3]>128]
  avg=tuple(round(sum(p[i] for p in op)/len(op),1) for i in range(3))
  print(tag,mat,avg)
