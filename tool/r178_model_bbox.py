# R178：解出 metalbucket01a.mdl 并读包围盒，判断 origin 在底部还是中心
import struct
from pathlib import Path
import srctools

VPK_PATH = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk"
OUT = Path(r"D:\L4D2_Work\r178_bucket_bbox")
vpk = srctools.VPK(VPK_PATH)
data = vpk["models/props_junk/metalbucket01a.mdl"].read()
hmin = struct.unpack_from("<3f", data, 104)
hmax = struct.unpack_from("<3f", data, 116)
eyepos = struct.unpack_from("<3f", data, 80)
print("hull_min", hmin, "hull_max", hmax, "eye", eyepos)
print("height", hmax[2] - hmin[2])
