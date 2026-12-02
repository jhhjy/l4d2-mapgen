# -*- coding: utf-8 -*-
"""列出各主题现有静态道具模型，供第77轮地形细节复用。"""
from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GROUPS = {
    "city": ["skyscraper_c1", "skyscraper_c2", "skyscraper_c3"],
    "metro": ["metro_c1", "metro_c2", "metro_c3"],
    "maze": ["maze_alone", "maze_c2", "maze_c3"],
    "island": ["island_c1", "island_c2", "island_c3"],
    "wheat": ["wheat_c1", "wheat_c2", "wheat_c3"],
}


def vmf(name):
    p = ROOT / "maps" / "campaign" / f"{name}.vmf"
    return p if p.exists() else ROOT / "maps" / f"{name}.vmf"


for group, names in GROUPS.items():
    counter = Counter()
    for name in names:
        text = vmf(name).read_text(encoding="utf-8", errors="ignore")
        counter.update(re.findall(
            r'"classname"\s+"prop_static"[^}]*?"model"\s+"([^"]+)"',
            text, re.S,
        ))
    print(f"### {group}")
    for model, count in counter.most_common(15):
        print(count, model)
