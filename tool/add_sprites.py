"""给 BSP 追加 env_sprite 光晕（纯视觉，无碰撞/导航影响）。

env_sprite 走内置 sprite 材质，运行期渲染，不写 lightmap。
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from add_dynamic_lights import entities_of


def add_sprites(src: Path, dst: Path, sprites):
    raw = bytearray(src.read_bytes())
    off, length, ver, four = struct.unpack_from("<iiii", raw, 12)
    text = bytes(raw[off:off + length]).decode("utf8", "ignore").rstrip("\x00")
    text = "\n".join(entities_of(text)) + "\n"
    for x, y, z, r, g, b, scale, mat in sprites:
        text += f"""
{{
"classname" "env_sprite"
"origin" "{x} {y} {z}"
"model" "{mat}"
"rendermode" "3"
"renderamt" "180"
"rendercolor" "{r} {g} {b}"
"scale" "{scale}"
"spawnflags" "0"
}}
"""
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
    px, py, pz = (float(v) for v in sys.argv[3:6])
    add_sprites(src, dst, [(px, py, pz, 255, 180, 100, 3.0, "sprites/light_glow02.vmt")])
    print("OK", dst)
