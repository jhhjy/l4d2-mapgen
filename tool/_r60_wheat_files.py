from srctools.vpk import VPK
from pathlib import Path
import fnmatch
for path in [Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk"), Path("maps/overgrowth_assets.vpk"), Path("maps/wheat_campaign.vpk")]:
 print("====",path)
 v=VPK(path)
 for f in v:
  n=f.name.lower()
  if "wheat" in n: print(n, f.size)
