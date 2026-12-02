# R178：列出 maze_alone 已用的非武器模型，找可复用且已预缓存的清洁类资产
import re
import struct
from pathlib import Path
from collections import Counter

BSP = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_alone.bsp")
raw = BSP.read_bytes()
ent_off, ent_len = struct.unpack_from("<ii", raw, 12)
text = raw[ent_off:ent_off + ent_len].decode("utf-8", "ignore")
models = Counter(re.findall(r'"model" "([^"]+)"', text))
for model, count in models.most_common():
    if "weapons/" not in model and "v_models" not in model and "w_models" not in model:
        print(count, model)
