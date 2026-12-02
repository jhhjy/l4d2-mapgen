# -*- coding: utf-8 -*-
"""修正 BSP ENTITIES lump 的 NUL 位置：原版文本末尾带一个 NUL，
追加细节时若直接拼在后面，引擎会在 NUL 处停止解析、忽略追加实体。
这里去掉中间的 NUL，并把唯一的 NUL 放回末尾。
"""
from pathlib import Path
import struct, sys

WS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = sys.argv[1:] or ["skyscraper_c1", "skyscraper_c2", "skyscraper_c3",
        "metro_c1", "metro_c2", "metro_c3",
        "island_c1", "island_c2", "island_c3", "wheat_c1"]

for name in MAPS:
    path = WS / f"maps/campaign/{name}.bsp"
    raw = path.read_bytes()
    o, l, v, c = struct.unpack_from("<iiii", raw, 12)
    text = raw[o:o + l].decode("utf-8", "ignore")
    clean = text.replace("\x00", "")
    if not clean.endswith("\n"):
        clean += "\n"
    clean += "\x00"
    raw = bytearray(raw)
    # 文本还在原位置，长度可能变化；覆盖写回原 offset 处
    raw[o:o + l] = clean.encode("utf-8")
    struct.pack_into("<iiii", raw, 12, o, len(clean), v, c)
    path.write_bytes(raw)
    print(f"{name}: entity text NUL fixed, len={len(clean)}")

