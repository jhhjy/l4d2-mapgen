# -*- coding: utf-8 -*-
"""只读：读取第三十三批候选模型包围盒。"""
from __future__ import annotations

import struct
from srctools.filesys import VPK

GAME = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2"
VPK_PATH = GAME + r"\left4dead2\pak01_dir.vpk"

MODELS = [
    "models/props_interiors/sofa_chair01.mdl",
    "models/props_interiors/sofa_chair02.mdl",
    "models/props_interiors/sofa01.mdl",
    "models/props_interiors/chair_office2.mdl",
    "models/props_interiors/coffee_table_rectangular.mdl",
    "models/props_urban/bench002.mdl",
    "models/props_urban/life_ring001.mdl",
    "models/props_urban/buoy001.mdl",
    "models/props_urban/buoy002.mdl",
    "models/props_urban/plastic_bucket001.mdl",
    "models/props_urban/dock_cleat001.mdl",
]

fs = VPK(VPK_PATH)
for path in MODELS:
    try:
        b = fs[path].read()
    except KeyError:
        print(f"{path:65s} MISSING")
        continue
    if len(b) < 128 or b[:4] != b"IDST":
        print(f"{path:65s} NOT_MDL")
        continue
    hmin = struct.unpack_from("<3f", b, 104)
    hmax = struct.unpack_from("<3f", b, 116)
    size = f"{hmax[0]-hmin[0]:.1f}x{hmax[1]-hmin[1]:.1f}x{hmax[2]-hmin[2]:.1f}"
    print(f"{path:65s} min={hmin} max={hmax} size={size}")
