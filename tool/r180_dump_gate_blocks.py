# R180：打印烧木闸与起爆器的原始实体块，确认输出连线和键名
import struct
from pathlib import Path

BSP = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_route_test.bsp")
data = BSP.read_bytes()
off, length = struct.unpack_from("<ii", data, 12)
text = data[off:off + length].decode("utf-8", "ignore").replace("\0", "")
for target in ("maze_wood_trig_0", "maze_blast_button_1", "maze_wood_timer_0"):
    idx = text.find(target)
    print("\n==", target, "==")
    print(text[max(0, idx - 120):idx + 900])
