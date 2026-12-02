# R177c：把垃圾桶改成 L4D2 服务端同步物理类 prop_physics_multiplayer
import hashlib
import re
import struct
from pathlib import Path

BSP = Path(r'maps\campaign\metro_c1.bsp')
VMF = Path(r'maps\campaign\metro_c1.vmf')
TARGET = b'"targetname" "r175_metro_c1_trashcan"'
OLD = b'prop_physics'
NEW = b'prop_physics_multiplayer'

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()

# ---------- BSP：重建 ENT 并重新对齐 PAK ----------
data = BSP.read_bytes()
off, length = struct.unpack_from('<ii', data, 12)
ent = data[off:off + length]
pos = ent.find(TARGET)
if pos < 0:
    raise SystemExit('BSP 里找不到目标实体')
start = ent.rfind(b'{', 0, pos)
end = ent.find(b'}', pos)
block = ent[start:end]
class_pos = block.find(b'"classname"')
# 用正则取类名值，避免把键名后的引号当成值的起点。
m = re.search(rb'"classname"\s+"([^"]*)"', block)
if not m or m.group(1) != OLD:
    raise SystemExit(f'BSP 类名不是 {OLD!r}: {m.group(1) if m else None!r}')
new_block = block[:m.start(1)] + NEW + block[m.end(1):]
new_block += b'\n' * ((4 - len(new_block) % 4) % 4)
new_ent = ent[:start] + new_block + ent[end:]
delta = len(new_ent) - len(ent)
pak_off, pak_len = struct.unpack_from('<ii', data, 12 + 40 * 16)
new_pak_off = pak_off + delta
# 先改 ENT，再改 PAK 偏移，最后整体重写；PAK 本体字节保持原样。
data = bytearray(data)
data[off:off + length] = new_ent
struct.pack_into('<ii', data, 12, off, len(new_ent))
struct.pack_into('<ii', data, 12 + 40 * 16, new_pak_off, pak_len)
BSP.write_bytes(data)

# ---------- VMF：同一实体同步类名 ----------
text = VMF.read_text(encoding='utf-8')
idx = text.find('"targetname" "r175_metro_c1_trashcan"')
if idx < 0:
    raise SystemExit('VMF 里找不到目标实体')
start = text.rfind('entity', 0, idx)
end = text.find('}', idx)
block = text[start:end]
if '"classname" "prop_physics"' not in block:
    raise SystemExit('VMF 类名不是 prop_physics')
text = text[:start] + block.replace('"classname" "prop_physics"', '"classname" "prop_physics_multiplayer"', 1) + text[end:]
VMF.write_text(text, encoding='utf-8')

print(f'ent_delta={delta} pak={pak_off}->{new_pak_off}')
print(f'bsp={BSP.stat().st_size} {sha(BSP)}')
print(f'vmf={VMF.stat().st_size} {sha(VMF)}')
