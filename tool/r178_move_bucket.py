# R178：把清水桶从右边缘外挪到拖把桶左前方，仍在默认视野内
import hashlib
import re
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "maze_alone.bsp"
VMF = ROOT / "maps" / "maze_alone.vmf"
TARGET = b'"targetname" "r178_maze_alone_clearbucket"'
OLD = b"2065.00 -25.00 2.00"
NEW = b"2000.00 -20.00 2.00"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


data = BSP.read_bytes()
off, length = struct.unpack_from("<ii", data, 12)
ent = data[off:off + length]
pos = ent.find(TARGET)
if pos < 0:
    raise SystemExit("BSP 找不到目标")
start = ent.rfind(b"{", 0, pos)
end = ent.find(b"}", pos)
block = ent[start:end]
m = re.search(rb'"origin"\s+"([^"]*)"', block)
if not m or m.group(1) != OLD:
    raise SystemExit(f"BSP origin 不匹配: {m.group(1) if m else None!r}")
new_block = block[:m.start(1)] + NEW + block[m.end(1):]
new_ent = ent[:start] + new_block + ent[end:]
data = bytearray(data)
data[off:off + length] = new_ent
BSP.write_bytes(data)

text = VMF.read_text(encoding="utf-8")
idx = text.find('"targetname" "r178_maze_alone_clearbucket"')
if idx < 0:
    raise SystemExit("VMF 找不到目标")
start = text.rfind("entity", 0, idx)
end = text.find("}", idx)
block = text[start:end]
if '"origin" "2065.00 -25.00 2.00"' not in block:
    raise SystemExit("VMF origin 不匹配")
text = text[:start] + block.replace('"origin" "2065.00 -25.00 2.00"', '"origin" "2000.00 -20.00 2.00"', 1) + text[end:]
VMF.write_text(text, encoding="utf-8")

print(f"bsp={BSP.stat().st_size} {sha(BSP)}")
print(f"vmf={VMF.stat().st_size} {sha(VMF)}")
