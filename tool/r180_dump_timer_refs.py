# 找出所有引用木闸定时器的实体/输出，确认是否有 logic_auto 或触发器在自动 Enable。
import struct
from pathlib import Path

bsp = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_route_test.bsp")
data = bsp.read_bytes()
off, length = struct.unpack_from("<ii", data, 12)
text = data[off:off + length].decode("utf-8", "ignore").replace("\0", "")
for block in text.split("{"):
    if "maze_wood_timer_0" in block:
        print("----")
        print(block.strip()[:1200])
