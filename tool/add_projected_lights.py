"""给 BSP 追加 env_projectedtexture 投射灯（运行期照亮世界 + 模型）。

用自制的径向 cookie 当光斑；不写 lightmap、不改几何/NAV。
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from add_dynamic_lights import entities_of


def projected(x, y, z, pitch, yaw=0, fov=70, farz=900, brightness=2.5,
              color="255 214 176", texture="effects/mz_lightcookie"):
    return f"""
{{
"classname" "env_projectedtexture"
"origin" "{x} {y} {z}"
"angles" "{pitch} {yaw} 0"
"lightfov" "{fov}"
"nearz" "4"
"farz" "{farz}"
"enabled" "1"
"lightonlytarget" "0"
"lightworld" "1"
"brightness" "{brightness}"
"color" "{color}"
"texturename" "{texture}"
"shadowdepth" "0"
"texturescale" "1"
}}
"""


def add(src: Path, dst: Path, items):
    raw = bytearray(src.read_bytes())
    off, length, ver, four = struct.unpack_from("<iiii", raw, 12)
    text = bytes(raw[off:off + length]).decode("utf8", "ignore").rstrip("\x00")
    text = "\n".join(entities_of(text)) + "\n"
    for args in items:
        text += projected(*args).strip() + "\n"
    if off + length == len(raw):
        raw = raw[:off]
    new_off = len(raw)
    data = (text + "\x00").encode("utf8")
    raw.extend(data)
    struct.pack_into("<iiii", raw, 12, new_off, len(data), ver, four)
    dst.write_bytes(raw)


if __name__ == "__main__":
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    add(src, dst, [(float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]),
                    float(sys.argv[6]))])
    print("OK", dst)
