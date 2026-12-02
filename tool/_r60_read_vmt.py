from srctools.vpk import VPK
from pathlib import Path
out=Path("references/r60_materials"); out.mkdir(parents=True,exist_ok=True)
targets=[("maps/overgrowth_assets.vpk","materials/models/props_foliage/wheatfield01.vmt"),
("D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2/pak01_dir.vpk","materials/models/props/de_inferno/hay_bails.vmt"),
("D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2/pak01_dir.vpk","materials/models/props/de_prodigy/tirestack.vmt"),
("D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2/pak01_dir.vpk","materials/models/props_vehicles/tractor01.vmt")]
for vp,target in targets:
 v=VPK(Path(vp))
 fi=v[target]
 print(type(fi),fi)
 data=fi.read()
 dest=out/Path(target).name
 dest.write_bytes(data)
 print("====",target,len(data))
 print(data.decode("utf-8",errors="replace"))
