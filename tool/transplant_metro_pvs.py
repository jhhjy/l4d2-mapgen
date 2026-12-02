# -*- coding: utf-8 -*-
"""把旧 BSP 的 PVS 可见性块移植到新 BSP（几何未变、仅改了实体时使用）。

L4D2 BSP 头：0..3 'VBSP'，4..7 version，8..11 mapRevision，
12 起 64 个 lump 目录项，每项 16 字节：fileofs/filelen/version/fourCC。
lump 4 是 PVS。新 BSP 由 -SkipVis 编译，PVS 为空；旧 BSP 的 PVS 仍然有效。
"""
from pathlib import Path
import struct, hashlib, sys

WS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BK = WS / "maps" / "_all_details_round40_backup_20261125"

def lump4(b):
    return struct.unpack_from("<iiii", b, 12 + 4 * 16)

def transplant(name):
    old = (BK / f"{name}.bsp").read_bytes()
    new = (WS / "maps" / "campaign" / f"{name}.bsp").read_bytes()
    oo, ol, ov, occ = lump4(old)
    no, nl, nv, ncc = lump4(new)
    if ol <= 0:
        raise SystemExit(f"{name}: 旧 BSP 没有 PVS")
    pvs = old[oo:oo + ol]
    if len(pvs) != ol:
        raise SystemExit(f"{name}: 旧 PVS 截断")
    new_off = len(new)
    # 把旧 PVS 追加到新 BSP 末尾，更新 lump 4 目录项
    new = bytearray(new)
    new.extend(pvs)
    struct.pack_into("<iiii", new, 12 + 4 * 16, new_off, ol, ov, occ)
    out = WS / "maps" / "campaign" / f"{name}.bsp"
    out.write_bytes(new)
    print(f"{name}: old PVS len={ol} sha1={hashlib.sha1(pvs).hexdigest()[:16]} -> new off={new_off} size={len(new)}")

for n in ["metro_c1", "metro_c2", "metro_c3"]:
    transplant(n)
