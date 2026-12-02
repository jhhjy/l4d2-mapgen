# -*- coding: utf-8 -*-
"""只读：列出指定地图的全部 prop_* 实体。"""
import re
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = {
    "island_c1": ROOT / "maps" / "campaign" / "island_c1.bsp",
    "island_c2": ROOT / "maps" / "campaign" / "island_c2.bsp",
    "island_c3": ROOT / "maps" / "campaign" / "island_c3.bsp",
    "wheat_c1": ROOT / "maps" / "campaign" / "wheat_c1.bsp",
    "skyscraper_c1": ROOT / "maps" / "campaign" / "skyscraper_c1.bsp",
    "skyscraper_c2": ROOT / "maps" / "campaign" / "skyscraper_c2.bsp",
    "skyscraper_c3": ROOT / "maps" / "campaign" / "skyscraper_c3.bsp",
}

BLOCK_RE = re.compile(r"\{[^{}]*\}", re.S)


def get(block: str, key: str) -> str:
    """从实体块里取一个 keyvalue。"""
    match = re.search(rf'"{re.escape(key)}"\s+"([^"]*)"', block)
    return match.group(1) if match else ""


for name, path in MAPS.items():
    data = path.read_bytes()
    off, length, _ver, _four = struct.unpack_from("<iii4s", data, 12)
    text = data[off:off + length].decode("latin-1", "replace")
    print(f"--- {name}")
    for match in BLOCK_RE.finditer(text):
        block = match.group(0)
        cls = get(block, "classname")
        if not cls.startswith("prop_"):
            continue
        print(
            f"  {cls:20s} {get(block, 'targetname'):18s} "
            f"{get(block, 'model'):48s} {get(block, 'origin'):24s} {get(block, 'angles')}"
        )
