# R177b：把垃圾桶从 Start Asleep 改为唤醒态，验证是否恢复玩家碰撞
import hashlib
import struct
from pathlib import Path

BSP = Path(r'maps\campaign\metro_c1.bsp')
VMF = Path(r'maps\campaign\metro_c1.vmf')
TARGET = b'"targetname" "r175_metro_c1_trashcan"'

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()

# ---------- BSP：原地替换 ENT 内 spawnflags，不改变长度 ----------
data = BSP.read_bytes()
lump = 0
off, length = struct.unpack_from('<ii', data, 12 + lump * 16)
ent = data[off:off + length]
pos = ent.find(TARGET)
if pos < 0:
    raise SystemExit('BSP 里找不到目标实体')
start = ent.rfind(b'{', 0, pos)
end = ent.find(b'}', pos)
block = ent[start:end]
if b'"spawnflags" "1"' not in block:
    raise SystemExit('BSP 目标实体不是 spawnflags 1')
new_block = block.replace(b'"spawnflags" "1"', b'"spawnflags" "0"', 1)
new_ent = ent[:start] + new_block + ent[end:]
data = data[:off] + new_ent + data[off + length:]
BSP.write_bytes(data)

# ---------- VMF：同步同一条实体 ----------
text = VMF.read_text(encoding='utf-8')
idx = text.find('"targetname" "r175_metro_c1_trashcan"')
if idx < 0:
    raise SystemExit('VMF 里找不到目标实体')
start = text.rfind('entity', 0, idx)
end = text.find('}', idx)
block = text[start:end]
if '"spawnflags" "1"' not in block:
    raise SystemExit('VMF 目标实体不是 spawnflags 1')
text = text[:start] + block.replace('"spawnflags" "1"', '"spawnflags" "0"', 1) + text[end:]
VMF.write_text(text, encoding='utf-8')

print(f'bsp={BSP.stat().st_size} {sha(BSP)}')
print(f'vmf={VMF.stat().st_size} {sha(VMF)}')
