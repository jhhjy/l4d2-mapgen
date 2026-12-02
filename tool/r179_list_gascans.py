# R179：列出 BSP 内所有 weapon_gascan 的坐标，排查出生点是否还有旧油桶
import re
import struct
from pathlib import Path

BSP = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_route_test.bsp")
data = BSP.read_bytes()
off, length = struct.unpack_from("<ii", data, 12)
text = data[off:off + length].decode("utf-8", "ignore").replace("\0", "")
for block in text.split("{")[1:]:
    if "weapon_gascan" in block:
        cls = re.search(r'"classname" "([^"]+)"', block)
        org = re.search(r'"origin" "([^"]+)"', block)
        print(cls.group(1) if cls else "?", org.group(1) if org else "?")
