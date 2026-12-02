# -*- coding: utf-8 -*-
"""只读：探测第十七批候选模型 hull，筛掉体量过大或过小的生活/街道件。"""
from pathlib import Path
import struct

from srctools.filesys import VPK

GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
VPK_PATH = GAME / "left4dead2" / "pak01_dir.vpk"

MODELS = [
    # 城市街道/广场
    "models/props_street/stopsign01.mdl",
    "models/props_street/firehydrant.mdl",
    "models/props_street/electrical_box01.mdl",
    "models/props_street/electrical_box02.mdl",
    "models/props_street/rent_sign.mdl",
    "models/props_street/rent_sign2.mdl",
    "models/props_street/awning_short.mdl",
    "models/props_street/roadsidereflector01.mdl",
    # 广场生活件
    "models/props_urban/ashtray_stand001.mdl",
    "models/props_urban/bench002.mdl",
    "models/props_urban/planter001_128.mdl",
    "models/props_urban/planter001_192.mdl",
    "models/props_urban/fountain001.mdl",
    "models/props_urban/mail_box001.mdl",
    "models/props_urban/mega_phone001.mdl",
    "models/props_urban/concrete_car_stop001.mdl",
    "models/props_urban/parkinglot_light001.mdl",
    # 营地/农场
    "models/props_urban/outhouse002.mdl",
    "models/props_urban/plastic_flamingo001.mdl",
    "models/props_urban/plastic_basin001.mdl",
    "models/props_urban/plastic_bucket001.mdl",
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
