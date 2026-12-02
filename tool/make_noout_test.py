# -*- coding: utf-8 -*-
"""生成 c2 测试图：保留 trigger_changelevel，但删掉 OnStartTouch 输出。

目的：验证开局自动换关是否来自多余的 Command 输出，而不是触发器本体。
"""
from __future__ import annotations

import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "maps" / "campaign" / "wheat_c2.bsp"
DST = ROOT / "maps" / "_lighttest" / "wheat_c2_noout.bsp"


def blocks(text: str):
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
                out.append((start, i + 1, text[start:i + 1]))
                start = None
    return out


raw = SRC.read_bytes()
off, length, ver, four = struct.unpack_from("<iiii", raw, 12)
text = raw[off:off + length].rstrip(b"\x00").decode("utf-8", "ignore")
kept = []
removed = 0
for start, end, block in blocks(text):
    if '"classname" "trigger_changelevel"' in block:
        lines = [ln for ln in block.splitlines() if '"OnStartTouch"' not in ln]
        removed += len(block.splitlines()) - len(lines)
        kept.append("\n".join(lines))
    else:
        kept.append(block)
new = "\n".join(kept) + "\n"
data = (new + "\x00").encode("utf-8")
out = bytearray(raw)
new_off = len(out)
out.extend(data)
struct.pack_into("<iiii", out, 12, new_off, len(data), ver, four)
DST.write_bytes(out)
print(f"{DST}: {len(out)} B, removed {removed} OnStartTouch lines")
