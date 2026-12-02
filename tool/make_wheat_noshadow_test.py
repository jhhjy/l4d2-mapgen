# -*- coding: utf-8 -*-
"""生成 c1 测试图：给麦田 prop_dynamic 加 disableshadows=1。"""
from __future__ import annotations

import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "maps" / "campaign" / "wheat_c1.bsp"
DST = ROOT / "maps" / "wheat_c1_noshadow.bsp"


def blocks(text):
    out = []
    depth = 0
    start = None
    for i, ch in enumerate(text):
        if ch == "{":
            depth += 1
            if depth == 1:
                start = i
        elif ch == "}":
            depth -= 1
            if depth == 0 and start is not None:
                out.append(text[start:i + 1])
                start = None
    return out


raw = SRC.read_bytes()
off, length, ver, four = struct.unpack_from("<iiii", raw, 12)
text = raw[off:off + length].rstrip(b"\x00").decode("utf-8", "ignore")
kept = []
added = 0
for block in blocks(text):
    if ('"classname" "prop_dynamic"' in block
            and "wheat_field_s01.mdl" in block
            and '"disableshadows"' not in block):
        block = block[:-1].rstrip() + '\n"disableshadows" "1"\n}'
        added += 1
    kept.append(block)
new = "\n".join(kept) + "\n"
data = (new + "\x00").encode("utf-8")
out = bytearray(raw)
new_off = len(out)
out.extend(data)
struct.pack_into("<iiii", out, 12, new_off, len(data), ver, four)
DST.write_bytes(out)
print(f"{DST}: {len(out)} B, 加了 {added} 个麦田 prop_dynamic")
