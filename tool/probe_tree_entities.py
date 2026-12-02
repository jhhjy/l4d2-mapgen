# -*- coding: utf-8 -*-
"""列出 11 图里 old_tree01 / cypress 相关实体的 classname 与坐标。"""
from __future__ import annotations
import re
from pathlib import Path

WS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OTHER = Path(r"C:\Users\<user>\Documents\agent-workspace")
MAPS = [
    ("skyscraper_c1", WS / "maps/campaign/skyscraper_c1.vmf"),
    ("skyscraper_c2", WS / "maps/campaign/skyscraper_c2.vmf"),
    ("skyscraper_c3", WS / "maps/campaign/skyscraper_c3.vmf"),
    ("metro_c1", WS / "maps/campaign/metro_c1.vmf"),
    ("metro_c2", WS / "maps/campaign/metro_c2.vmf"),
    ("metro_c3", WS / "maps/campaign/metro_c3.vmf"),
    ("maze_alone", WS / "maps/maze_alone.vmf"),
    ("island_c1", WS / "maps/campaign/island_c1.vmf"),
    ("island_c2", WS / "maps/campaign/island_c2.vmf"),
    ("island_c3", WS / "maps/campaign/island_c3.vmf"),
    ("wheat_c1", OTHER / "maps/campaign/wheat_c1.vmf"),
]
for name, path in MAPS:
    text = path.read_text(encoding="utf-8", errors="ignore")
    ents = re.findall(r"entity\s*\{([\s\S]*?)\n\}", text)
    print(f"\n== {name}")
    for e in ents:
        m = re.search(r'"model"\s+"([^"]+)"', e)
        if not m or not re.search(r"old_tree|cypress", m.group(1), re.I):
            continue
        cls = re.search(r'"classname"\s+"([^"]+)"', e)
        tgt = re.search(r'"targetname"\s+"([^"]+)"', e)
        origin = re.search(r'"origin"\s+"([-\d.]+) ([-\d.]+) ([-\d.]+)"', e)
        scale = re.search(r'"uniformscale"\s+"([^"]+)"', e)
        org = ",".join(origin.groups()) if origin else "?"
        print(f"  {cls.group(1) if cls else '?':22s} {m.group(1):55s} {org:28s} scale={scale.group(1) if scale else '-'} target={tgt.group(1) if tgt else '-'}")
