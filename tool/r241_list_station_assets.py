# -*- coding: utf-8 -*-
"""R241：只读列出可用于地铁站台/候车室的模型与贴花资源。

仅在 pak01_dir.vpk 索引里查名字，不解包大文件。
"""
from __future__ import annotations

from pathlib import Path
from srctools.filesys import VPK

GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
VPK_PATH = GAME / "left4dead2" / "pak01_dir.vpk"
fs = VPK(str(VPK_PATH))

# 分组的模型关键词，避免一次输出上千条。
MODEL_GROUPS = {
    "clock": ["clock"],
    "sign": ["sign", "wayfind", "direction", "exit"],
    "hazard": ["hazard", "caution", "wet_floor", "wetfloor", "warning"],
    "rail": ["handrail", "railing", "guardrail", "turnstile"],
    "ticket": ["ticket", "vending", "kiosk", "map_board", "schedule"],
    "light": ["ceiling_light", "fluorescent", "light_fixture", "station_light"],
}
DECAL_KEYS = ["hazard", "caution", "stripe", "yellow", "wet", "grime", "stain", "dirt", "scuff"]

models = {k: [] for k in MODEL_GROUPS}
decals = []
for fi in fs:
    name = fi.name.lower()
    if name.endswith(".mdl"):
        for group, keys in MODEL_GROUPS.items():
            if any(key in name for key in keys):
                models[group].append(fi.name)
    elif name.endswith(".vmt") and "/decals/" in name:
        if any(key in name for key in DECAL_KEYS):
            decals.append(fi.name)

for group, names in models.items():
    print(f"\n[{group}] {len(names)}")
    for name in sorted(names)[:50]:
        print(" ", name)
print(f"\n[decals] {len(decals)}")
for name in sorted(decals)[:80]:
    print(" ", name)
