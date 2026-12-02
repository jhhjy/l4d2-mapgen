# -*- coding: utf-8 -*-
"""检查 15 图天气/颜色实体，并导出关键键值。"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ["skyscraper_c1", "skyscraper_c2", "skyscraper_c3",
        "metro_c1", "metro_c2", "metro_c3",
        "maze_alone", "maze_c2", "maze_c3",
        "island_c1", "island_c2", "island_c3",
        "wheat_c1", "wheat_c2", "wheat_c3"]
KEYS = {
    "env_fog_controller", "env_tonemap_controller", "env_sun",
    "light_environment", "color_correction", "env_rain", "env_snow",
    "fog_volume", "env_fire", "env_steam", "info_sun",
}


def vmf_path(name):
    p = ROOT / "maps" / "campaign" / f"{name}.vmf"
    return p if p.exists() else ROOT / "maps" / f"{name}.vmf"


def blocks(text):
    """粗略按顶层 entity 大括号切片。"""
    for m in re.finditer(r'^entity\s*$', text, re.M):
        start = m.start()
        brace = text.find("{", start)
        if brace < 0:
            continue
        depth = 0
        for i in range(brace, len(text)):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    yield text[start:i + 1]
                    break


def kv(block):
    return dict(re.findall(r'"([^"]+)"\s+"([^"]*)"', block))


rows = []
for name in MAPS:
    p = vmf_path(name)
    text = p.read_text(encoding="utf-8", errors="ignore")
    counts = Counter()
    ents = []
    for b in blocks(text):
        d = kv(b)
        cls = d.get("classname", "")
        counts[cls] += 1
        if cls in KEYS:
            ents.append({"classname": cls, **d})
    rows.append({"map": name, "counts": {k: counts[k] for k in KEYS if counts[k]}, "entities": ents})
    print(name, rows[-1]["counts"])
    for e in ents:
        print(" ", e.get("classname"),
              {k: v for k, v in e.items() if k not in ("classname", "id", "spawnflags")})

(ROOT / "reports" / "compile_test" / "r77_entities_before.json").write_text(
    json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8"
)
