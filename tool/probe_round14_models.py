# -*- coding: utf-8 -*-
"""只读：打印第十四批候选街道家具模型 hull 尺寸。"""
from pathlib import Path
import struct

from srctools.filesys import VPK

GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
VPK_PATH = GAME / "left4dead2" / "pak01_dir.vpk"

MODELS = [
    "models/props_urban/bench001.mdl",
    "models/props_urban/bench002.mdl",
    "models/props_urban/fire_hydrant001.mdl",
    "models/props_urban/ashtray_stand001.mdl",
    "models/props_urban/mail_box001.mdl",
    "models/props_urban/mega_phone001.mdl",
    "models/props_urban/garbage_can001.mdl",
    "models/props_urban/street_banner01.mdl",
    "models/props_urban/planter001_128.mdl",
    "models/props_urban/plastic_flamingo001.mdl",
    "models/props_urban/plastic_bucket001.mdl",
    "models/props_interiors/trashcan01.mdl",
    "models/props_downtown/atm.mdl",
    "models/props_downtown/cigarettemachine.mdl",
    "models/props_downtown/bollards_ornate.mdl",
    "models/props_downtown/sign_stop.mdl",
    "models/props_downtown/sign_noparking.mdl",
    "models/props_downtown/sign_post.mdl",
    "models/props_equipment/snack_machine.mdl",
    "models/props_equipment/snack_machine2.mdl",
    "models/props_equipment/snack_machine_glass.mdl",
    "models/props_unique/airport/luggage1.mdl",
    "models/props_unique/airport/luggage2.mdl",
    "models/props_unique/airport/luggage3.mdl",
    "models/props_unique/airport/luggage4.mdl",
    "models/props_unique/airport/luggage_pile1.mdl",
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
