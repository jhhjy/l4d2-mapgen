"""给 BSP 追加静态 light 实体，供 vrad 烘焙到 lightmap。

静态光只进烘焙光照：世界 brush/静态道具变亮，不会像 light_dynamic 那样
把玩家手里的枪和手臂打爆。几何、PVS、NAV 不动，只重算 lightmap。
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from add_dynamic_lights import entities_of


def light(x, y, z, r=255, g=214, b=170, intensity=260, dist=1600):
    return f"""
{{
"classname" "light"
"origin" "{x} {y} {z}"
"_light" "{r} {g} {b} {intensity}"
"_distance" "{dist}"
"_fifty_percent_distance" "{max(200, dist // 3)}"
"_zero_percent_distance" "{dist}"
"spawnflags" "0"
}}
"""


def add_static(src: Path, dst: Path, lights):
    raw = bytearray(src.read_bytes())
    off, length, ver, four = struct.unpack_from("<iiii", raw, 12)
    text = bytes(raw[off:off + length]).decode("utf8", "ignore").rstrip("\x00")
    text = "\n".join(entities_of(text)) + "\n"
    for item in lights:
        text += light(*item).strip() + "\n"
    if off + length == len(raw):
        raw = raw[:off]
    new_off = len(raw)
    data = (text + "\x00").encode("utf8")
    raw.extend(data)
    struct.pack_into("<iiii", raw, 12, new_off, len(data), ver, four)
    dst.write_bytes(raw)


if __name__ == "__main__":
    src = Path(sys.argv[1])
    dst = Path(sys.argv[2])
    add_static(src, dst, [
        (2000, 2600, 700),
        (-3181, 600, 700),
        (-5575, -1200, 700),
        (2872, 4300, 700),
        (-7146, -7061, 560),
    ])
    print("OK", dst)
