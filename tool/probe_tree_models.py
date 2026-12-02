# -*- coding: utf-8 -*-
"""统计 11 图 VMF 中的植被/枯木模型，供替换方案使用。"""
from __future__ import annotations
import re, collections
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
KEYS = ("old_tree", "swamp_rockcypress", "swamp_cypress", "tree_", "logpile", "stump", "dead", "branch", "pine", "oak", "willow")
for name, path in MAPS:
    if not path.exists():
        print(f"\n== {name}: MISSING {path}")
        continue
    text = path.read_text(encoding="utf-8", errors="ignore")
    ents = re.findall(r"entity\s*\{([\s\S]*?)\n\}", text)
    c = collections.Counter()
    for e in ents:
        m = re.search(r'"model"\s+"([^"]+)"', e)
        if m:
            model = m.group(1)
            if any(k in model.lower() for k in KEYS):
                c[model] += 1
    print(f"\n== {name}: {sum(c.values())} tree/wood-ish entities, {len(c)} models")
    for model, n in c.most_common():
        print(f"{n:4d} {model}")
