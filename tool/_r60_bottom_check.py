from pathlib import Path
from srctools.bsp import BSP
from srctools.filesys import VPKFileSystem
from srctools.mdl import Model
fs=VPKFileSystem(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk")
b=BSP("maps/wheat_c1.bsp")
for e in b.ents.entities:
 if str(e.get("targetname","")).startswith("og_r60_clutter_"):
  m=Model(fs,fs[e["model"]]); sc=float(e.get("modelscale",1)); z=float(e["origin"].split()[2])
  bottom=z+m.hull_min.z*sc
  print(f'{e["targetname"][-3:]} z={z:.0f} minz={m.hull_min.z:.1f} sc={sc:.2f} bottom={bottom:.1f} model={Path(e["model"]).name}')
