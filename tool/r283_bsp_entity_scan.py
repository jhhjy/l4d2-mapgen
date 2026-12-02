# -*- coding: utf-8 -*-
"""R283 附查：扫描 metro_c2/c3 的 BSP 原始字节，确认 BSP 里是否真有 CT 出生点实体。

只读，不写文件。BSP 的实体 lump 在 L4D2 里通常不压缩，可直接按字节搜。
"""
from pathlib import Path
import re

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
TARGETS = [
    ("metro_c2", ROOT / "maps" / "campaign" / "metro_c2.bsp"),
    ("metro_c3", ROOT / "maps" / "campaign" / "metro_c3.bsp"),
    ("metro_c1", ROOT / "maps" / "campaign" / "metro_c1.bsp"),
]

NEEDLES = [b"info_player_counterterrorist", b"counterterrorist", b"info_player_start", b"info_player_terrorist"]


def scan(name: str, path: Path) -> None:
    """按块读取，统计每个关键串出现次数，避免一次性载入 25 MB。"""
    if not path.exists():
        print(f"{name}: MISSING {path}")
        return
    counts = {n: 0 for n in NEEDLES}
    overlap = max(len(n) for n in NEEDLES) - 1
    tail = b""
    with path.open("rb") as f:
        while True:
            chunk = f.read(1 << 20)
            if not chunk:
                break
            buf = tail + chunk
            for n in NEEDLES:
                counts[n] += buf.count(n)
            tail = buf[-overlap:]
    print(f"--- {name}  {path.stat().st_size} B ---")
    for n in NEEDLES:
        print(f"  {n.decode():32s} {counts[n]}")


for nm, p in TARGETS:
    scan(nm, p)
