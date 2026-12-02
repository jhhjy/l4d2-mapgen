# R177e：把垃圾桶 origin 抬到玩家脚底地板高度，修正埋地 78 单位的问题
import hashlib
import re
import struct
from pathlib import Path

BSP = Path(r'maps\campaign\metro_c1.bsp')
VMF = Path(r'maps\campaign\metro_c1.vmf')
TARGET = b'"targetname" "r175_metro_c1_trashcan"'
OLD_ORIGIN = b'-2550.00 4050.00 -666.00'
NEW_ORIGIN = b'-2550.00 4050.00 -730.00'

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
m = re.search(rb'"origin"\s+"([^"]*)"', block)
if not m or m.group(1) != OLD_ORIGIN:
    raise SystemExit(f'BSP origin 不匹配: {m.group(1) if m else None!r}')
new_block = block[:m.start(1)] + NEW_ORIGIN + block[m.end(1):]
# 注意：匹配位置是相对 block 的，必须先替换 block，再拼回 ENT。
new_ent = ent[:start] + new_block + ent[end:]
data = bytearray(data)
data[off:off + length] = new_ent
BSP.write_bytes(data)

text = VMF.read_text(encoding='utf-8')
idx = text.find('"targetname" "r175_metro_c1_trashcan"')
if idx < 0:
    raise SystemExit('VMF 里找不到目标实体')
start = text.rfind('entity', 0, idx)
end = text.find('}', idx)
block = text[start:end]
if f'"origin" "{OLD_ORIGIN.decode()}"' not in block:
    raise SystemExit('VMF origin 不匹配')
text = text[:start] + block.replace(f'"origin" "{OLD_ORIGIN.decode()}"', f'"origin" "{NEW_ORIGIN.decode()}"', 1) + text[end:]
VMF.write_text(text, encoding='utf-8')

print(f'bsp={BSP.stat().st_size} {sha(BSP)}')
print(f'vmf={VMF.stat().st_size} {sha(VMF)}')

