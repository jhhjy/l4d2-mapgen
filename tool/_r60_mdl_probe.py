from srctools.filesys import VPKFileSystem
from srctools.mdl import Model
fs=VPKFileSystem(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk")
f=fs["models/props_debris/concrete_debris128pile001a.mdl"]
m=Model(fs,f)
print(type(m))
for a in dir(m):
 if not a.startswith("_"):
  try: print(a,repr(getattr(m,a))[:300])
  except Exception as e: print(a,e)
