# -*- coding: utf-8 -*-
"""只读：探测第二十二批候选模型 hull，先筛掉体量明显过大/过小的道具。"""
from pathlib import Path
import struct

from srctools.filesys import VPK

GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
VPK_PATH = GAME / "left4dead2" / "pak01_dir.vpk"

MODELS = [
    # 站台行李/服务推车
    "models/props_interiors/hotel_cart.mdl",
    "models/props_c17/hospital_cart01.mdl",
    "models/props_fairgrounds/metal_cart3.mdl",
    "models/props/de_prodigy/pushcart.mdl",
    # 站台导视/公共设施
    "models/props_mall/mall_directory.mdl",
    "models/props_interiors/drinking_fountain.mdl",
    "models/props_unique/airport/line_post.mdl",
    "models/props_street/rent_sign.mdl",
    "models/props_urban/ashtray_stand001.mdl",
    "models/props_mall/mall_kioskb.mdl",
    "models/props_mall/mall_kioskc.mdl",
]

fs = VPK(str(VPK_PATH))
for model in MODELS:
    try:
        data = fs[model].read()
        hmin = struct.unpack_from("<3f", data, 104)
        hmax = struct.unpack_from("<3f", data, 116)
        size = tuple(round(hmax[i] - hmin[i], 2) for i in range(3))
        print(f"{model} | min={tuple(round(v,2) for v in hmin)} max={tuple(round(v,2) for v in hmax)} size={size}")
    except Exception as exc:
        print(f"{model} | ERROR {exc!r}")
