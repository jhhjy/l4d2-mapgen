# R178：列出出生点右侧 350 单位内的道具，排查水桶被箱子遮挡
import re
import struct
from pathlib import Path

BSP = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_alone.bsp")
raw = BSP.read_bytes()
ent_off, ent_len = struct.unpack_from("<ii", raw, 12)
text = raw[ent_off:ent_off + ent_len].decode("utf-8", "ignore")
for block in re.findall(r"\{[^{}]*\}", text, re.S):
    if '"model"' not in block:
        continue
    fields = dict(re.findall(r'"([^"]+)" "([^"]*)"', block))
    try:
        x, y, z = map(float, fields.get("origin", "0 0 0").split())
    except ValueError:
        continue
    if 1700 < x < 2200 and -300 < y < 80:
        print(fields.get("targetname", "-"), fields.get("classname"), round(x), round(y), round(z), fields.get("model"))
