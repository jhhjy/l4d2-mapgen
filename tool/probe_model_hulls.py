# -*- coding: utf-8 -*-
"""只读：读取候选模型的 hull_min/hull_max，用于贴地摆放。"""
from __future__ import annotations

import struct

from srctools.filesys import VPK

GAME = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2"
VPK_PATH = GAME + r"\left4dead2\pak01_dir.vpk"

MODELS = [
    "models/props_fairgrounds/traffic_barrel.mdl",
    "models/props_urban/oil_drum001.mdl",
    "models/props_junk/wood_crate002a.mdl",
    "models/props_crates/static_crate_40.mdl",
    "models/props_urban/garbage_can001.mdl",
    "models/props_urban/garbage_can002.mdl",
    "models/props_street/trashbin01.mdl",
    "models/props_interiors/trashcan01.mdl",
    "models/props_urban/bench002.mdl",
    "models/props_urban/ashtray_stand001.mdl",
    "models/props_equipment/phone_booth_indoor.mdl",
    "models/props_urban/planter001_128.mdl",
    "models/props_foliage/urban_pot_square01.mdl",
    "models/props_fairgrounds/garbage_pile01.mdl",
    "models/props_urban/highway_barrel001.mdl",
    "models/props_junk/barrel_fire.mdl",
    "models/props_street/trafficlight01.mdl",
    "models/props_downtown/booth01.mdl",
]


def main() -> int:
    fs = VPK(VPK_PATH)
    print(f"{'model':60s} {'hull_min':>30s} {'hull_max':>30s} size")
    for path in MODELS:
        try:
            b = fs[path].read()
        except KeyError:
            print(f"{path:60s} MISSING")
            continue
        if len(b) < 128 or b[:4] != b"IDST":
            print(f"{path:60s} NOT_MDL")
            continue
        hmin = struct.unpack_from("<3f", b, 104)
        hmax = struct.unpack_from("<3f", b, 116)
        size = f"{hmax[0]-hmin[0]:.1f}x{hmax[1]-hmin[1]:.1f}x{hmax[2]-hmin[2]:.1f}"
        print(f"{path:60s} {hmin!s:>30s} {hmax!s:>30s} {size}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
