# -*- coding: utf-8 -*-
"""R233 调试：打印 wheat_c2 BSP lump 偏移与注入前后长度。"""
import struct
from pathlib import Path
p=Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\wheat_c2.bsp")
raw=p.read_bytes()
h=[struct.unpack_from("<iiii",raw,12+i*16) for i in range(64)]
for i in (0,40):
 print(i,h[i])
print("file",len(raw),"ent_end",h[0][0]+h[0][1],"pak_off",h[40][0],"tail",len(raw)-h[40][0])
print("gap_ent_to_pak",h[40][0]-(h[0][0]+h[0][1]))
print("sum_head_lumps",12+64*16)
