# R179：校验关卡路径版 BSP 的三桶油位置与文件哈希
import hashlib
import re
import struct
from pathlib import Path

BSP = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_route_test.bsp")
data = BSP.read_bytes()
off, length = struct.unpack_from("<ii", data, 12)
text = data[off:off + length].decode("utf-8", "ignore")
origins = re.findall(r'"origin" "([^"]+)"', text)
print("bytes", len(data))
print("sha256", hashlib.sha256(data).hexdigest().upper())
for x, y in ((128, 2176), (640, 2688), (2944, 2176)):
    hit = [o for o in origins if o.startswith(f"{x} {y} ")]
    print("gascan", x, y, "hit", hit)
