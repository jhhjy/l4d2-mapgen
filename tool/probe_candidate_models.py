# -*- coding: utf-8 -*-
"""只读：打印候选模型 hull 尺寸，帮助选点。"""
from pathlib import Path
import struct
from srctools.filesys import VPK

GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
VPK_PATH = GAME / "left4dead2" / "pak01_dir.vpk"

MODELS = [
    "models/props_equipment/cooler.mdl",
    "models/props_equipment/sleeping_bag1.mdl",
    "models/props_equipment/sleeping_bag2.mdl",
    "models/props_equipment/sleeping_bag3.mdl",
    "models/props_unique/firepit_campground.mdl",
    "models/props_placeable/radio_box.mdl",
    "models/props_urban/plastic_bucket001.mdl",
    "models/props_interiors/water_cooler.mdl",
    "models/props_furniture/chair2.mdl",
    "models/props_interiors/table_folding.mdl",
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
