# R177d：改用普通 prop_dynamic + solid 6，验证模型包围盒碰撞
import hashlib
import re
import struct
from pathlib import Path

BSP = Path(r'maps\campaign\metro_c1.bsp')
VMF = Path(r'maps\campaign\metro_c1.vmf')
TARGET = b'"targetname" "r175_metro_c1_trashcan"'
OLD = b'prop_physics_multiplayer'
NEW = b'prop_dynamic'

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()

data = BSP.read_bytes()
off, length = struct.unpack_from('<ii', data, 12)
ent = data[off:off + length]
pos = ent.find(TARGET)
if pos < 0:
    raise SystemExit('BSP 里找不到目标实体')
start = ent.rfind(b'{', 0, pos)
end = ent.find(b'}', pos)
block = ent[start:end]
m = re.search(rb'"classname"\s+"([^"]*)"', block)
if not m or m.group(1) != OLD:
    raise SystemExit(f'BSP 类名不是 {OLD!r}: {m.group(1) if m else None!r}')
new_block = block[:m.start(1)] + NEW + block[m.end(1):]
new_block += b'\n' * ((4 - len(new_block) % 4) % 4)
new_ent = ent[:start] + new_block + ent[end:]
delta = len(new_ent) - len(ent)
pak_off, pak_len = struct.unpack_from('<ii', data, 12 + 40 * 16)
data = bytearray(data)
data[off:off + length] = new_ent
struct.pack_into('<ii', data, 12, off, len(new_ent))
struct.pack_into('<ii', data, 12 + 40 * 16, pak_off + delta, pak_len)
BSP.write_bytes(data)

text = VMF.read_text(encoding='utf-8')
idx = text.find('"targetname" "r175_metro_c1_trashcan"')
if idx < 0:
    raise SystemExit('VMF 里找不到目标实体')
start = text.rfind('entity', 0, idx)
end = text.find('}', idx)
block = text[start:end]
if f'"classname" "{OLD.decode()}"' not in block:
    raise SystemExit('VMF 类名不匹配')
text = text[:start] + block.replace(f'"classname" "{OLD.decode()}"', f'"classname" "{NEW.decode()}"', 1) + text[end:]
VMF.write_text(text, encoding='utf-8')

print(f'ent_delta={delta} pak={pak_off}->{pak_off + delta}')
print(f'bsp={BSP.stat().st_size} {sha(BSP)}')
print(f'vmf={VMF.stat().st_size} {sha(VMF)}')
