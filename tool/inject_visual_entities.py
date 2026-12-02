"""向 BSP 的 ENTITIES lump 追加纯视觉实体，不改几何、PVS、NAV、光照。"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")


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
                out.append(text[start:i + 1])
                start = None
    return out


def append_entities(src: Path, dst: Path, blocks: str):
    raw = bytearray(src.read_bytes())
    off, length, ver, four = struct.unpack_from("<iiii", raw, 12)
    text = bytes(raw[off:off + length]).decode("utf8", "ignore").rstrip("\x00")
    # 只保留顶层实体块，确保追加前没有游离花括号
    text = "\n".join(entities_of(text)) + "\n"
    text += blocks.strip() + "\n"
    if off + length == len(raw):
        raw = raw[:off]
    new_off = len(raw)
    data = (text + "\x00").encode("utf8")
    raw.extend(data)
    struct.pack_into("<iiii", raw, 12, new_off, len(data), ver, four)
    dst.write_bytes(raw)


TONEMAP_BLOCK = """
{
"classname" "env_tonemap_controller"
"targetname" "round47_tonemap"
}
{
"classname" "logic_auto"
"OnMapSpawn" "round47_tonemap,SetAutoExposureMin,1.0,0,-1"
"OnMapSpawn" "round47_tonemap,SetAutoExposureMax,2.0,0,-1"
"OnMapSpawn" "round47_tonemap,SetTonemapRate,0.25,0,-1"
}
"""


if __name__ == "__main__":
    src = Path(sys.argv[1])
    dst = Path(sys.argv[2])
    append_entities(src, dst, TONEMAP_BLOCK)
    print(dst, dst.stat().st_size)
