# -*- coding: utf-8 -*-
"""只读：探测第二十三批候选模型 hull，先筛掉体量明显过大/过小的道具。"""
from pathlib import Path
import struct

from srctools.filesys import VPK

GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
VPK_PATH = GAME / "left4dead2" / "pak01_dir.vpk"

MODELS = [
    # 医疗/清洁/推车类
    "models/props_c17/hospital_cart01.mdl",
    "models/props_unique/mopbucket01.mdl",
    "models/props_fairgrounds/metal_cart.mdl",
    "models/props_fairgrounds/metal_cart2.mdl",
    "models/props_fairgrounds/metal_cart3.mdl",
    # 站台/商场服务设施
    "models/props_mall/information_desk.mdl",
    "models/props_mall/info_desk_signage.mdl",
    "models/props_equipment/security_desk1.mdl",
    "models/props_equipment/turnstile01.mdl",
    "models/props_unique/airport/line_post.mdl",
    # 座椅/展示/告示
    "models/props_mall/mall_bench.mdl",
    "models/props_mall/mall_bench2.mdl",
    "models/props_mall/mall_display_06.mdl",
    "models/props_mall/mall_display_10.mdl",
    "models/props_street/rent_sign.mdl",
    "models/props_street/rent_sign2.mdl",
    "models/props_urban/ashtray_stand001.mdl",
    # 行李/柜体
    "models/props_unique/airport/luggage4.mdl",
    "models/props_interiors/medicalcabinet02.mdl",
    "models/props_interiors/file_cabinet1_group.mdl",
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
