from srctools.filesys import VPKFileSystem
from srctools.mdl import Model
fs=VPKFileSystem(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk")
for p in ["models/props_urban/guardrail001_256.mdl","models/props_debris/concrete_debris256pile001a.mdl","models/props_vehicles/cara_95sedan_wrecked.mdl","models/props_vehicles/flatnose_truck_wrecked.mdl","models/props_fairgrounds/barn_truss_01.mdl"]:
 m=Model(fs,fs[p]); print(p,"skins",m.skins)
