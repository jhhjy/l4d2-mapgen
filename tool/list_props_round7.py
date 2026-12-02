# -*- coding: utf-8 -*-
"""只读：列出 11 图 BSP 内所有 prop_* 实体及坐标，用于第七批选点。"""
from __future__ import annotations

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


def get(block: str, key: str) -> str:
    m = re.search(rf'"{re.escape(key)}"\s+"([^"]*)"', block)
    return m.group(1) if m else ""


def main() -> int:
    for name, path in MAPS.items():
        data = path.read_bytes()
        off, length, _ver, _four = struct.unpack_from("<iii4s", data, 12)
        text = data[off:off + length].decode("latin-1", "replace")
        rows = []
        for m in BLOCK_RE.finditer(text):
            block = m.group(0)
            cls = get(block, "classname")
            if not cls.startswith("prop_"):
                continue
            model = get(block, "model").split("/")[-1]
            try:
                x, y, z = [float(v) for v in get(block, "origin").split()[:3]]
            except ValueError:
                continue
            rows.append((cls, model, x, y, z, get(block, "angles")))
        print(f"\n## {name} ({len(rows)} props)")
        for cls, model, x, y, z, ang in rows:
            print(f"{cls:24s} {model:26s} {x:9.1f} {y:9.1f} {z:8.1f}  {ang}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
