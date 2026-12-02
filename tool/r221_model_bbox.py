"""读取 fire_escape 模型包围盒，判断能否当天桥。"""
import struct
from pathlib import Path
from srctools.vpk import VPK

PAK = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk")
OUT = Path(r"D:\L4D2_Work\r221_model")
OUT.mkdir(parents=True, exist_ok=True)
for name in ("models/props_urban/fire_escape_wide_lower.mdl",
             "models/props_urban/fire_escape_wide_upper.mdl"):
    data = VPK(str(PAK))[name].read()
    p = OUT / Path(name).name
    p.write_bytes(data)
    # studiohdr_t：eyeposition/illumposition/hull_min/hull_max 共 6 个 vec3
    vals = struct.unpack_from("<6f", data, 80)
    print(name, p.stat().st_size, "eyepos/illum/hull_min/hull_max", vals)
