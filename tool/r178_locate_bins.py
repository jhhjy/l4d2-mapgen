# R178：列出全部非武器模型及 origin，定位正前方白色桶的真实身份
import re
import struct
from pathlib import Path
from collections import Counter

BSP = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_alone.bsp")
raw = BSP.read_bytes()
ent_off, ent_len = struct.unpack_from("<ii", raw, 12)
text = raw[ent_off:ent_off + ent_len].decode("utf-8", "ignore")
for block in re.findall(r"\{[^{}]*\}", text, re.S):
    fields = dict(re.findall(r'"([^"]+)" "([^"]*)"', block))
    model = fields.get("model", "")
    if not model or any(k in model for k in ("weapons/", "v_models", "w_models")):
        continue
    if "trash" in model or "bucket" in model or "bin" in model:
        print(fields.get("targetname", "-"), fields.get("classname"), fields.get("origin"), model)
