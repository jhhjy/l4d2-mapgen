from srctools.filesys import VPKFileSystem
from srctools.bsp import BSP
fs=VPKFileSystem(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk")
p="maps/c1m1_hotel.bsp"
f=fs[p]
b=BSP(f)
print("map",p)
for e in b.ents.entities:
 if e["classname"]=="env_fog_controller":
  print({k:v for k,v in e.items() if k not in ("id","classname")})
