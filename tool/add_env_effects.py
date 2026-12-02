"""给 BSP 追加 env_fire / env_smokestack 环境特效（纯视觉）。

env_fire 自带火焰与可选的动态光照；env_smokestack 生成烟柱。
两者都不改几何/碰撞/NAV。
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from add_dynamic_lights import entities_of


def append_entities(src: Path, dst: Path, blocks: list[str]):
    raw = bytearray(src.read_bytes())
    off, length, ver, four = struct.unpack_from("<iiii", raw, 12)
    text = bytes(raw[off:off + length]).decode("utf8", "ignore").rstrip("\x00")
    text = "\n".join(entities_of(text)) + "\n"
    for block in blocks:
        text += block.strip() + "\n"
    if off + length == len(raw):
        raw = raw[:off]
    new_off = len(raw)
    data = (text + "\x00").encode("utf8")
    raw.extend(data)
    struct.pack_into("<iiii", raw, 12, new_off, len(data), ver, four)
    dst.write_bytes(raw)


def fire(x, y, z, size=48, lightradius=180):
    return f"""
{{
"classname" "env_fire"
"origin" "{x} {y} {z}"
"firesize" "{size}"
"firehealth" "20"
"firetype" "1"
"ignitionpoint" "0"
"damagescale" "0.2"
"lightradius" "{lightradius}"
"lightcolor" "255 170 90"
"spawnflags" "1"
}}
"""


def smoke(x, y, z):
    return f"""
{{
"classname" "env_smokestack"
"origin" "{x} {y} {z}"
"BaseSpread" "24"
"SpreadSpeed" "10"
"Speed" "24"
"StartSize" "24"
"EndSize" "72"
"Rate" "10"
"JetLength" "64"
"Twist" "0"
"SmokeMaterial" "particle/SmokeStack.vmt"
"rendercolor" "110 105 100"
"renderamt" "90"
}}
"""


if __name__ == "__main__":
    src = Path(sys.argv[1])
    dst = Path(sys.argv[2])
    mode = sys.argv[3]
    x, y, z = (float(v) for v in sys.argv[4:7])
    if mode == "fire":
        append_entities(src, dst, [fire(x, y, z)])
    else:
        append_entities(src, dst, [smoke(x, y, z)])
    print("OK", dst)
