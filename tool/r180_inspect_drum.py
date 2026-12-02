# R180：原样打印油桶实体块，保留不可见分隔符，定位崩溃原因
import struct
from pathlib import Path

BSP = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_route_test.bsp")
data = BSP.read_bytes()
off, length = struct.unpack_from("<ii", data, 12)
text = data[off:off + length].decode("utf-8", "ignore").replace("\0", "")
idx = text.find("maze_wood_drum_0")
start = text.rfind("{", 0, idx)
end = text.find("}", idx)
print(text[start:end + 1].encode("unicode_escape").decode("ascii"))
