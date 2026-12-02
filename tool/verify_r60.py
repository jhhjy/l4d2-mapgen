# -*- coding: utf-8 -*-
"""第60轮静态校验：实体、模型、材质、贴图、lighting 未变。"""
from pathlib import Path
import hashlib, json, re
from srctools.bsp import BSP
from srctools.filesys import VPKFileSystem
from srctools.mdl import Model

ROOT=Path.cwd(); MAPS=ROOT/"maps"; CAMP=MAPS/"campaign"
fs=VPKFileSystem(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk")
out={}
for name in ("wheat_c1","wheat_c2","wheat_c3"):
 bsp=BSP(MAPS/f"{name}.bsp"); old=BSP(MAPS/f"{name}.bsp.bak-r60")
 ents=[e for e in bsp.ents.entities if str(e.get("targetname","")).startswith("og_r60_clutter_")]
 models={str(e["model"]) for e in ents}
 missing=[]
 for m in sorted(models):
  if m not in fs: missing.append(m)
  else:
   try: Model(fs,fs[m])
   except Exception as ex: missing.append(f"{m}: {ex}")
 # 比对 lighting / texdata / visibility
 lumps={}
 for lump in ("LIGHTING","TEXDATA","VISIBILITY"):
  cur_l=next((l.data for l in bsp.lumps.values() if l.type.name==lump),b"")
  old_l=next((l.data for l in old.lumps.values() if l.type.name==lump),b"")
  lumps[lump]={"size":len(cur_l),"same":cur_l==old_l,"sha16":hashlib.sha256(cur_l).hexdigest().upper()[:16]}
 vmf=(CAMP/f"{name}.vmf").read_text(encoding="utf-8",errors="ignore")
 vn=vmf.count('"targetname" "og_r60_clutter_')
 oldvn=vmf.count('"targetname" "og_r59_clutter_')
 hay_blocks=sum(1 for m in re.finditer(r'(?m)^entity\s*\{[\s\S]*?^\}',vmf) if 'og_r59' in m.group(0))
 out[name]={"props":len(ents),"vmf_props":vn,"old_r59_vmf":oldvn,"models":len(models),"missing_models":missing,"lumps":lumps,"trigger_changelevel":sum(1 for e in bsp.ents.entities if e["classname"]=="trigger_changelevel")}
# 贴图校验
from srctools.vtf import VTF
for p in [ROOT/"tool/generated/r60/C_s060_b110/materials/models/props_foliage/wheatfield01.vtf",ROOT/"tool/generated/materials/wheat/ground_drygrass.vtf"]:
 with open(p,"rb") as f:
  v=VTF.read(f)
  out.setdefault("textures",{})[p.name]={"size":[v.width,v.height],"format":str(v.format),"bytes":p.stat().st_size}
(MAPS/"r60_verify.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(out,ensure_ascii=False,indent=2))
