# -*- coding: utf-8 -*-
"""R232：算 island_c2 门刷体模型 *1..*5 的包围盒。"""
from __future__ import annotations

import struct
from pathlib import Path

BSP = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\island_c2.bsp")
raw = BSP.read_bytes()
LH = 12
models_off, models_len, _ver, _four = struct.unpack_from("<iiii", raw, LH + 14 * 16)
count = models_len // 64
print("models", count, "len", models_len)
for i in range(min(count, 12)):
    base = models_off + i * 64
    mins = struct.unpack_from("<3f", raw, base)
    maxs = struct.unpack_from("<3f", raw, base + 12)
    origin = struct.unpack_from("<3f", raw, base + 24)
    headnode, firstface, numfaces = struct.unpack_from("<iii", raw, base + 36)
    print(f"*{i} min=({mins[0]:.1f},{mins[1]:.1f},{mins[2]:.1f}) max=({maxs[0]:.1f},{maxs[1]:.1f},{maxs[2]:.1f}) "
          f"origin=({origin[0]:.1f},{origin[1]:.1f},{origin[2]:.1f}) faces={firstface}+{numfaces}")
