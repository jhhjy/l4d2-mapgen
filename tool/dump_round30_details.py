# -*- coding: utf-8 -*-
"""导出候选地图的 detail 实体坐标，便于挑选第三十批落点。"""

import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = {
    "skyscraper_c1": ROOT / "maps" / "campaign" / "skyscraper_c1.vmf",
    "skyscraper_c3": ROOT / "maps" / "campaign" / "skyscraper_c3.vmf",
    "metro_c1": ROOT / "maps" / "campaign" / "metro_c1.vmf",
    "island_c2": ROOT / "maps" / "campaign" / "island_c2.vmf",
}
BLOCK_RE = re.compile(r"\{[^{}]*\}", re.S)


def get(block: str, key: str) -> str:
    m = re.search(rf'"{re.escape(key)}"\s+"([^"]*)"', block)
    return m.group(1) if m else ""


for map_name, path in MAPS.items():
    text = path.read_text(encoding="utf-8", errors="replace")
    rows = []
    for m in BLOCK_RE.finditer(text):
        block = m.group(0)
        target = get(block, "targetname")
        if "detail" not in target.lower():
            continue
        rows.append((target, get(block, "model"), get(block, "origin"), get(block, "angles")))
    print(f"\n== {map_name} ({len(rows)}) ==")
    for target, model, origin, angles in rows:
        print(f"{target:28s} {origin:24s} {angles:12s} {model}")
