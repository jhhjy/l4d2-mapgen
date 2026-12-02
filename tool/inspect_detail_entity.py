# -*- coding: utf-8 -*-
"""检查旧 BSP 细节实体的 classname 和 model。"""
from pathlib import Path
import struct, re

B = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\_all_details_round40_backup_20261125\skyscraper_c1.bsp")
raw = B.read_bytes()
o, l, v, cc = struct.unpack_from("<iiii", raw, 12)
text = raw[o:o + l].decode("utf-8", "ignore")
for block in re.findall(r"\{[\s\S]*?\n\}", text):
    if "c1_detail_" not in block:
        continue
    cls = re.search(r'"classname"\s+"([^"]+)"', block)
    model = re.search(r'"model"\s+"([^"]+)"', block)
    print(cls.group(1) if cls else "?", model.group(1) if model else "?")
    print(block[:300].replace("\n", " | "))
    break
