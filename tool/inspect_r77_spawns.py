# -*- coding: utf-8 -*-
"""检查 15 图出生点、地面道具锚点和 cameras 标记。"""
from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ["skyscraper_c1", "skyscraper_c2", "skyscraper_c3",
        "metro_c1", "metro_c2", "metro_c3",
        "maze_alone", "maze_c2", "maze_c3",
        "island_c1", "island_c2", "island_c3",
        "wheat_c1", "wheat_c2", "wheat_c3"]
GROUND_HINT = re.compile(r"rock|rubble|weed|bush|grass|wheat|hay|tree|fern", re.I)


def path(name):
    p = ROOT / "maps" / "campaign" / f"{name}.vmf"
    return p if p.exists() else ROOT / "maps" / f"{name}.vmf"


for name in MAPS:
    text = path(name).read_text(encoding="utf-8", errors="ignore")
    starts = []
    for block in re.findall(r"entity\s*\{(.*?)\n\}", text, re.S):
        if '"classname" "info_player_start"' not in block:
            continue
        m = re.search(r'"origin"\s+"([^"]+)"', block)
        if m:
            starts.append(m.group(1))
    props = []
    for block in re.findall(r"entity\s*\{(.*?)\n\}", text, re.S):
        if '"classname" "prop_static"' not in block:
            continue
        mm = re.search(r'"model"\s+"([^"]+)"', block)
        mo = re.search(r'"origin"\s+"([^"]+)"', block)
        if mm and mo:
            props.append((mm.group(1), mo.group(1)))
    anchors = [(m, o) for m, o in props if GROUND_HINT.search(m)]
    print(f"{name}: starts={len(starts)} {starts[:3]} props={len(props)} ground_anchors={len(anchors)} cameras={'cameras' in text}")
    print("  ", anchors[:5])
