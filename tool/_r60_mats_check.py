from srctools.filesys import VPKFileSystem
from srctools.mdl import Model
from pathlib import Path
fs=VPKFileSystem(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk")
for p in ["models/props_debris/concrete_debris128pile001a.mdl","models/props_debris/concrete_debris256pile001a.mdl","models/props_debris/concrete_debris256barricade001a.mdl","models/props_debris/concrete_chunk01c.mdl","models/props_debris/concrete_chunk07a.mdl","models/props_urban/guardrail001_256.mdl","models/props_vehicles/cara_95sedan_wrecked.mdl"]:
 m=Model(fs,fs[p]); print("====",p)
 print("mats",m.cdmaterials,"skins",m.skins)
 for tex in m.iter_textures(): print("  ",tex)
