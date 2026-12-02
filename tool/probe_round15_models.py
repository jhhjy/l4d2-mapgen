# -*- coding: utf-8 -*-
"""只读：打印第十五批候选模型 hull 尺寸，判断哪些适合外围摆放。"""
from pathlib import Path
import struct

from srctools.filesys import VPK

GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
VPK_PATH = GAME / "left4dead2" / "pak01_dir.vpk"

MODELS = [
    # 农场机械：拖拉机是第十五批的重点候选
    "models/props_vehicles/tractor.mdl",
    "models/props_vehicles/tractor01.mdl",
    # 海岛/海岸：船、浮标、岸边障碍
    "models/props_urban/boat001.mdl",
    "models/props_urban/boat002.mdl",
    "models/props_urban/buoy001.mdl",
    "models/props_urban/buoy002.mdl",
    "models/props_unique/waterfront_obstacle.mdl",
    # 外围补给点备选：已用过的可见家具，确认尺寸即可
    "models/props_fairgrounds/metal_cart.mdl",
    "models/props_urban/wood_pallet001a.mdl",
    "models/props_fairgrounds/traffic_barrel.mdl",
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
