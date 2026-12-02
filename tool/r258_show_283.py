# -*- coding: utf-8 -*-
"""打印 283/10650 及其连接，确认地面连接。"""
import re
from pathlib import Path
P = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r258_connected_export.txt")
text = P.read_text(encoding="utf-8", errors="ignore")
def be(s, ob):
    d=0;q=False;esc=False
    for i in range(ob,len(s)):
        c=s[i]
        if q:
            if esc: esc=False
            elif c=='\\': esc=True
            elif c=='"': q=False
            continue
        if c=='"': q=True
        elif c=='{': d+=1
        elif c=='}':
            d-=1
            if d==0: return i+1
for aid in (283,10650):
    m=re.search(rf'\n\t"{aid}"\n\t\{{', text)
    if not m:
        print(aid,"MISSING"); continue
    ob=text.index("{",m.start()); e=be(text,ob); b=text[m.start():e]
    def c(tag):
        mm=re.search(rf'"{tag}"\s*\{{(.*?)\}}',b,re.S)
        if not mm:return None
        d=dict(re.findall(r'"(x|y|z)"\s*"(-?[0-9.]+)"',mm.group(1)))
        return tuple(float(d[k]) for k in "xyz")
    print("AREA",aid,"NW",c("NorthWest"),"NE",c("NorthEast"),"SW",c("SouthWest"),"SE",c("SouthEast"))
    for side in ("North","East","South","West"):
        mm=re.search(rf'"{side}"\s*\{{(.*?)\}}',b,re.S)
        if mm: print(" ",side,re.findall(r'"\d+"\s*"([0-9]+)"',mm.group(1)))

