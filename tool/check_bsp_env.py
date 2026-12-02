"""打印 15 图 BSP 的 skyname 与雾参数，便于交付前核对。"""
from __future__ import annotations

import re
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
NAMES = [
    "skyscraper_c1", "skyscraper_c2", "skyscraper_c3",
    "metro_c1", "metro_c2", "metro_c3",
    "maze_alone", "maze_c2", "maze_c3",
    "island_c1", "island_c2", "island_c3",
    "wheat_c1", "wheat_c2", "wheat_c3",
]


def path(name: str) -> Path:
    p = ROOT / "maps" / "campaign" / f"{name}.bsp"
    return p if p.exists() else ROOT / "maps" / f"{name}.bsp"


for name in NAMES:
    raw = path(name).read_bytes()
    off, length, _, _ = struct.unpack_from("<iiii", raw, 12)
    text = raw[off:off + length].decode("utf8", "ignore")
    sky = re.search(r'"skyname" "([^"]*)"', text)
    fog = re.search(
        r'"fogcolor" "([^"]*)"[\s\S]*?'
        r'"fogstart" "([^"]*)"[\s\S]*?'
        r'"fogend" "([^"]*)"',
        text,
    )
    print(f"{name:14} sky={sky.group(1) if sky else '-':24} fog={fog.groups() if fog else '-'}")
