# R178 定稿：从原始 BSP 单次插入普通 prop_dynamic 水桶，避免 override 启动崩溃
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BASE = Path(r"D:\L4D2_Work\r178_maze_alone_clearbucket_20261129-1745\bsp.bsp")
BSP = ROOT / "maps" / "maze_alone.bsp"

raw = BASE.read_bytes()
h = [struct.unpack_from("<iiii", raw, 12 + i * 16) for i in range(64)]
ent_off, ent_len = h[0][0], h[0][1]
pak_off, _ = h[40][0], h[40][1]
block = (
    '{\n'
    '"classname" "prop_dynamic_override"\n'
    '"targetname" "r178_maze_alone_clearbucket"\n'
    '"model" "models/props_junk/metalbucket01a.mdl"\n'
    '"origin" "2070.00 -175.00 9.10"\n'
    '"angles" "0.00 25.00 0.00"\n'
    '"solid" "0"\n'
    '"modelscale" "1.0"\n'
    '"spawnflags" "0"\n'
    '"rendermode" "0"\n'
    '}\n'
).encode("ascii")
new_ent = raw[ent_off:ent_off + ent_len].rstrip(b"\x00 \t\r\n") + b"\n" + block
new_ent += b"\n" * ((4 - len(new_ent) % 4) % 4)
delta = len(new_ent) - ent_len
body = raw[:ent_off] + new_ent + raw[pak_off:]
header = bytearray(raw[:12 + 64 * 16])
for i, (off, length, version, fourcc) in enumerate(h):
    if i == 0:
        off, length = ent_off, len(new_ent)
    elif off >= pak_off and length:
        off += delta
    struct.pack_into("<iiii", header, 12 + i * 16, off, length, version, fourcc)
BSP.write_bytes(bytes(header) + body[12 + 64 * 16:])
print(BSP.stat().st_size)
