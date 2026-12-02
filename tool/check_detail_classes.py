# -*- coding: utf-8 -*-
"""统计旧 BSP 各图 detail 实体的 classname 分布。"""
from pathlib import Path
import struct, re, collections

BK = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\_all_details_round40_backup_20261125")
NAMES = ["skyscraper_c1","skyscraper_c2","skyscraper_c3","metro_c1","metro_c2","metro_c3","island_c1","island_c2","island_c3","wheat_c1"]

def blocks(text):
    out=[]; d=0; s=-1
    for i,ch in enumerate(text):
        if ch=="{":
            if d==0: s=i
            d+=1
        elif ch=="}":
            d-=1
            if d==0 and s>=0: out.append(text[s:i+1]); s=-1
    return out

for n in NAMES:
    b=(BK/f"{n}.bsp").read_bytes(); o,l,v,cc=struct.unpack_from("<iiii",b,12)
    text=b[o:o+l].decode("utf-8","ignore")
    cnt=collections.Counter()
    for e in blocks(text):
        if "detail" not in e.lower(): continue
        m=re.search(r'"classname"\s+"([^"]+)"',e)
        if m: cnt[m.group(1)]+=1
    print(n,cnt)
