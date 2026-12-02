"""量取 shack_deck / grate 模型包围盒。"""
import struct
from pathlib import Path
from srctools.vpk import VPK

PAK = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk")
vpk = VPK(str(PAK))
for n in [
    "models/props_shacks/shack_deck01.mdl",
    "models/props_shacks/shack_deck01a.mdl",
    "models/props_highway/bridge_gratesupports.mdl",
]:
    d = vpk[n].read()
    vals = struct.unpack_from("<12f", d, 80)
    hmin = vals[6:9]
    hmax = vals[9:12]
    size = tuple(round(hmax[i] - hmin[i], 1) for i in range(3))
    print(n, "size", size, "min", tuple(round(x, 1) for x in hmin), "max", tuple(round(x, 1) for x in hmax))
