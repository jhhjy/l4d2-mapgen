"""量取候选梁模型的包围盒。"""
import struct
from pathlib import Path
from srctools.vpk import VPK

PAK = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk")
OUT = Path(r"D:\L4D2_Work\r221_model")
OUT.mkdir(parents=True, exist_ok=True)
names = [
    "models/props_highway/bridge_beam_top.mdl",
    "models/props_highway/bridge_beam_bottom.mdl",
    "models/props_highway/bridge_512_botbeam.mdl",
    "models/props_buildings/warehouse_roofbeams.mdl",
    "models/props_fairgrounds/stadium_truss.mdl",
]
vpk = VPK(str(PAK))
for name in names:
    data = vpk[name].read()
    p = OUT / Path(name).name
    p.write_bytes(data)
    vals = struct.unpack_from("<12f", data, 80)
    eyepos, illum, hmin, hmax = vals[0:3], vals[3:6], vals[6:9], vals[9:12]
    size = tuple(round(hmax[i] - hmin[i], 1) for i in range(3))
    print(Path(name).name, p.stat().st_size, "size", size, "min", tuple(round(v, 1) for v in hmin), "max", tuple(round(v, 1) for v in hmax))
