# -*- coding: utf-8 -*-
"""只读：读取 11 张图 BSP 的出生点/检查点，打印坐标与朝向。"""
import re
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = {
    "skyscraper_c1": ROOT / "maps" / "campaign" / "skyscraper_c1.bsp",
    "skyscraper_c2": ROOT / "maps" / "campaign" / "skyscraper_c2.bsp",
    "skyscraper_c3": ROOT / "maps" / "campaign" / "skyscraper_c3.bsp",
    "metro_c1": ROOT / "maps" / "campaign" / "metro_c1.bsp",
    "metro_c2": ROOT / "maps" / "campaign" / "metro_c2.bsp",
    "metro_c3": ROOT / "maps" / "campaign" / "metro_c3.bsp",
    "maze_alone": ROOT / "maps" / "maze_alone.bsp",
    "island_c1": ROOT / "maps" / "campaign" / "island_c1.bsp",
    "island_c2": ROOT / "maps" / "campaign" / "island_c2.bsp",
    "island_c3": ROOT / "maps" / "campaign" / "island_c3.bsp",
    "wheat_c1": ROOT / "maps" / "campaign" / "wheat_c1.bsp",
}

BLOCK_RE = re.compile(r"\{[^{}]*\}", re.S)
KEY_RE = re.compile(r'"([^"]*)"\s+"([^"]*)"')


def get(block: str, key: str) -> str:
    """从实体块里取一个 keyvalue。"""
    match = re.search(rf'"{re.escape(key)}"\s+"([^"]*)"', block)
    return match.group(1) if match else ""


for name, path in MAPS.items():
    data = path.read_bytes()
    off, length, _ver, _four = struct.unpack_from("<iii4s", data, 12)
    text = data[off:off + length].decode("latin-1", "replace")
    starts = []
    for match in BLOCK_RE.finditer(text):
        block = match.group(0)
        cls = get(block, "classname")
        if cls not in ("info_player_start", "info_player_start_checkpoint"):
            continue
        starts.append((cls, get(block, "targetname"), get(block, "origin"), get(block, "angles")))
    print(f"--- {name}")
    for row in starts[:8]:
        print("  ", row)
    if not starts:
        print("   (none)")
