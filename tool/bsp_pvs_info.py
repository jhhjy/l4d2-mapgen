# -*- coding: utf-8 -*-
"""读取 BSP 的 lump 表（L4D2 header 有 mapRevision，lumps 从 12 开始），输出 PVS 长度/SHA1。"""
from pathlib import Path
import sys, hashlib, struct

WS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
for p in sys.argv[1:]:
    path = Path(p)
    b = path.read_bytes()
    ident, ver, rev = b[0:4], struct.unpack_from("<i", b, 4)[0], struct.unpack_from("<i", b, 8)[0]
    lumps = []
    for i in range(64):
        off, ln, v, unc = struct.unpack_from("<iiii", b, 12 + i * 16)
        lumps.append((off, ln, v, unc))
    off, ln, v, unc = lumps[4]
    data = b[off:off + ln] if ln > 0 else b""
    print(f"{path.name}: size={len(b)} ver={ver} rev={rev} PVS off={off} len={ln} sha1={hashlib.sha1(data).hexdigest()[:16]}")
