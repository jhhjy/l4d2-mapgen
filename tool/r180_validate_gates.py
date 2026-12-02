# R180：校验烧木闸/定时爆破闸的实体与输出是否都进了 BSP
import re
import struct
from pathlib import Path

BSP = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_route_test.bsp")
data = BSP.read_bytes()
off, length = struct.unpack_from("<ii", data, 12)
text = data[off:off + length].decode("utf-8", "ignore").replace("\0", "")
blocks = text.split("{")[1:]
targets = ("maze_wood", "maze_blast", "maze_gate_cmd")
for target in targets:
    print(f"\n== {target} ==")
    for block in blocks:
        if target in block and '"classname"' in block:
            cls = re.search(r'"classname" "([^"]+)"', block)
            name = re.search(r'"targetname" "([^"]+)"', block)
            outs = len(re.findall(r'"OutputName"', block))
            keys = re.findall(r'"(fire_size|fire_duration|health|material|StartDisabled|RefireTime|spawnflags)" "([^"]+)"', block)
            print(cls.group(1) if cls else "?", name.group(1) if name else "-", "outputs", outs, keys)
print("\nfire_size total", text.count('"fire_size"'))
