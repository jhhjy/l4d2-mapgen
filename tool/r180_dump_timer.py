# 打印木闸定时器、木闸、红桶、触发器的完整 BSP 实体键，确认谁在自动点火。
import re
import struct
from pathlib import Path

bsp = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_route_test.bsp")
data = bsp.read_bytes()
off, length = struct.unpack_from("<ii", data, 12)
text = data[off:off + length].decode("utf-8", "ignore").replace("\0", "")
for block in text.split("{"):
    if '"targetname" "maze_wood_timer_0"' in block or '"targetname" "maze_wood_gate_0"' in block:
        print("{" + block.strip())
