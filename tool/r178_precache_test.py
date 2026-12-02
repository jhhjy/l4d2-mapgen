# R178：给 worldspawn 增加 precache_model，再插入金属清水桶，验证新模型可见性
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BASE = Path(r"D:\L4D2_Work\r178_maze_alone_clearbucket_20261129-1745\bsp.bsp")
BSP = ROOT / "maps" / "maze_alone.bsp"
MODEL = "models/props_junk/metalbucket01a.mdl"

raw = BASE.read_bytes()
h = [struct.unpack_from("<iiii", raw, 12 + i * 16) for i in range(64)]
ent_off, ent_len = h[0][0], h[0][1]
pak_off = h[40][0]
text = raw[ent_off:ent_off + ent_len].decode("utf-8", "ignore")
# 在 worldspawn 的右花括号前插入 precache 键，确保模型进预缓存表
wpos = text.find('"classname" "worldspawn"')
wend = text.find("}", wpos)
text = text[:wend] + f'\n"precache_model" "{MODEL}"\n' + text[wend:]
block = (
    '{\n'
    '"classname" "prop_dynamic_override"\n'
    '"targetname" "r178_maze_alone_clearbucket"\n'
    f'"model" "{MODEL}"\n'
    '"origin" "1920.00 -150.00 9.10"\n'
    '"angles" "0.00 25.00 0.00"\n'
    '"solid" "0"\n'
    '"modelscale" "1.0"\n'
    '"spawnflags" "0"\n'
    '"rendermode" "0"\n'
    '}\n'
)
new_ent = (text.rstrip("\x00 \t\r\n") + "\n" + block).encode("ascii")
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
print(BSP.stat().st_size, "precache_added", MODEL in text)
