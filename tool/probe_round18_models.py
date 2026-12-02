# -*- coding: utf-8 -*-
"""只读：探测第十八批候选模型 hull。"""
from pathlib import Path
import struct
from srctools.filesys import VPK

GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
VPK_PATH = GAME / "left4dead2" / "pak01_dir.vpk"
MODELS = [
    "models/props_office/vending_machine01.mdl",
    "models/props/cs_office/vending_machine.mdl",
    "models/props_street/newspaper_dispensers.mdl",
    "models/props_equipment/phone_booth_indoor.mdl",
    "models/props_trainstation/bench_indoor001a.mdl",
    "models/props_mall/mall_bench.mdl",
    "models/props_urban/ashtray_stand001.mdl",
    "models/props_junk/gascan001a.mdl",
    "models/props_junk/trashbin01a.mdl",
    "models/props_interiors/trashcan01.mdl",
    "models/props_urban/tire001.mdl",
    "models/props_urban/planter001_128.mdl",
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
