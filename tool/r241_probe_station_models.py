# -*- coding: utf-8 -*-
"""R241：扩展搜索地铁站台可用模型，并读取关键模型 hull。

只读 VPK 索引与 MDL 头，不解包贴图、不启动游戏。
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
from r92_island_c3_groundfix import model_hull  # noqa: E402

from srctools.filesys import VPK

GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
fs = VPK(str(GAME / "left4dead2" / "pak01_dir.vpk"))

KEYS = ["fluorescent", "ceiling_light", "light_fixture", "station", "subway", "platform", "metro", "turnstile", "exit_ceiling", "exit_wall", "info_desk_signage"]
names = []
for fi in fs:
    name = fi.name.lower()
    if name.endswith(".mdl") and any(k in name for k in KEYS):
        names.append(fi.name)
for n in sorted(names):
    print(n)
print("TOTAL", len(names))

print("\nHULLS")
for model in (
    "models/props_urban/ceiling_light001.mdl",
    "models/props/cs_office/exit_ceiling.mdl",
    "models/props/cs_office/exit_wall.mdl",
    "models/props_mall/info_desk_signage.mdl",
    "models/props_equipment/turnstile01.mdl",
):
    h = model_hull(model)
    if h:
        print(model, "min", [round(x, 2) for x in h[0]], "max", [round(x, 2) for x in h[1]])
    else:
        print(model, "NO_HULL")
