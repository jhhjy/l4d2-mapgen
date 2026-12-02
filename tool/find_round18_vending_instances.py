# -*- coding: utf-8 -*-
"""查找 11 图中已存在的售货机实例，参考作者用过的 yaw。"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = {
    "c1": ROOT / "maps/campaign/skyscraper_c1.bsp",
    "c2": ROOT / "maps/campaign/skyscraper_c2.bsp",
    "c3": ROOT / "maps/campaign/skyscraper_c3.bsp",
    "m1": ROOT / "maps/campaign/metro_c1.bsp",
    "m2": ROOT / "maps/campaign/metro_c2.bsp",
    "m3": ROOT / "maps/campaign/metro_c3.bsp",
    "maze": ROOT / "maps/maze_alone.bsp",
    "i1": ROOT / "maps/campaign/island_c1.bsp",
    "i2": ROOT / "maps/campaign/island_c2.bsp",
    "i3": ROOT / "maps/campaign/island_c3.bsp",
    "wheat": ROOT / "maps/campaign/wheat_c1.bsp",
}
PAT = re.compile(r'"model"\s*"models/props_office/vending_machine01\.mdl"[\s\S]{0,500}?\}', re.I)

for tag, path in MAPS.items():
    data = path.read_bytes()
    # 简单在 ENTITIES 文本里找；BSP 是二进制但 ENTITIES 段是明文
    text = data.decode("latin-1", errors="ignore")
    for m in PAT.finditer(text):
        block = m.group(0)
        def grab(k):
            mm = re.search(rf'"{k}"\s*"([^"]*)"', block)
            return mm.group(1) if mm else "?"
        print(tag, grab("targetname"), grab("origin"), grab("angles"))
