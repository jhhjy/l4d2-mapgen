# -*- coding: utf-8 -*-
"""只读：探测第二十批候选模型 hull，先筛掉体量明显过大/过小的道具。"""
from pathlib import Path
import struct

from srctools.filesys import VPK

GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
VPK_PATH = GAME / "left4dead2" / "pak01_dir.vpk"

MODELS = [
    # 站台候车/行李类
    "models/props_unique/airport/luggage3.mdl",
    "models/props_unique/airport/line_post.mdl",
    "models/props_mall/mall_bench.mdl",
    "models/props_mall/mall_bench2.mdl",
    "models/props_interiors/chairlobby01.mdl",
    # 城市街角公共设施
    "models/props_urban/fire_hydrant001.mdl",
    "models/props_street/firehydrant.mdl",
    "models/props_urban/mail_box001.mdl",
    "models/props_street/stopsign01.mdl",
    "models/props_urban/shopping_cart001.mdl",
    "models/props_street/trashbin01.mdl",
    "models/props_street/rent_sign.mdl",
    "models/props_urban/hotel_chair001.mdl",
    "models/props_urban/round_table001.mdl",
    "models/props_mall/mall_directory.mdl",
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
