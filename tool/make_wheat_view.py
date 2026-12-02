"""生成仅用于视觉截图的 wheat_c1 副本：移除 trigger_changelevel，避免开局自动切关。"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "maps" / "campaign" / "wheat_c1.bsp"
DST = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "maps" / "wheat_c1_view.bsp"


def entities_of(text: str):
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


raw = bytearray(SRC.read_bytes())
ent_off, ent_len, ent_ver, ent_four = struct.unpack_from("<iiii", raw, 12)
text = bytes(raw[ent_off:ent_off + ent_len]).decode("utf8", "ignore").rstrip("\x00")
blocks = entities_of(text)
kept = []
for start, end, block in blocks:
    if '"classname" "trigger_changelevel"' in block:
        continue
    kept.append(block)
new = "\n".join(kept) + "\n"
if ent_off + ent_len == len(raw):
    raw = raw[:ent_off]
new_off = len(raw)
data = (new + "\x00").encode("utf8")
raw.extend(data)
struct.pack_into("<iiii", raw, 12, new_off, len(data), ent_ver, ent_four)
DST.write_bytes(raw)
print(f"{DST}: {len(raw)} bytes, removed {len(blocks) - len(kept)} trigger_changelevel")
