# -*- coding: utf-8 -*-
"""只读：探测第十六批候选模型 hull，筛掉体量过大或过小的街道/农场件。"""
from pathlib import Path
import struct

from srctools.filesys import VPK

GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
VPK_PATH = GAME / "left4dead2" / "pak01_dir.vpk"

MODELS = [
    # 城市街角交通/生活件
    "models/props_street/trafficlight01_off.mdl",
    "models/props_street/stopsign01.mdl",
    "models/props_street/firehydrant.mdl",
    "models/props_street/trashbin01.mdl",
    "models/props_street/electrical_box01.mdl",
    "models/props_street/newspaper_dispensers.mdl",
    "models/props_equipment/phone_booth.mdl",
    "models/props_urban/bench001.mdl",
    # 农场补给件
    "models/props/de_inferno/hay_bail_stack.mdl",
    "models/props_unique/haybails_single.mdl",
    "models/props_equipment/gas_pump.mdl",
    "models/props_equipment/irrigation_system.mdl",
    "models/props_equipment/irrigation_system_end.mdl",
    "models/props_mill/silo_01.mdl",
    # 海岸备选
    "models/props_urban/boat002.mdl",
    "models/props_urban/buoy001.mdl",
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
