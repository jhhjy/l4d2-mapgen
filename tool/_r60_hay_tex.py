from srctools.vpk import VPK
from srctools.vtf import VTF
from pathlib import Path
from PIL import Image
v=VPK(Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk"))
out=Path("references/r60_materials"); out.mkdir(parents=True,exist_ok=True)
for name in ["materials/models/props/de_inferno/hay_bails.vtf","materials/models/props/de_prodigy/tirestack.vtf","materials/models/props_vehicles/tractor01.vtf"]:
 fi=v[name]; data=fi.read(); p=out/Path(name).name; p.write_bytes(data)
 with open(p,"rb") as f:
  vtf=VTF.read(f); im=vtf.get(mipmap=0).to_PIL().convert("RGBA")
  im.save(p.with_suffix(".png"))
  px=list(im.getdata()); opaque=[q for q in px if q[3]>128]
  avg=tuple(round(sum(q[i] for q in opaque)/len(opaque),1) for i in range(3)) if opaque else None
  print(name,"size",im.size,"alpha0",sum(1 for q in px if q[3]==0),"avg",avg)
