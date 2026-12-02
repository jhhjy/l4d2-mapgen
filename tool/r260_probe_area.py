# -*- coding: utf-8 -*-
import re, sys
from pathlib import Path
p=Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\skyscraper_c2.vmf")
src=p.read_text(encoding="utf-8")
PLANE=re.compile(r'"plane" "\(([^)]+)\) \(([^)]+)\) \(([^)]+)\)"')
ID=re.compile(r'"id" "([0-9]+)"')
def bend(s,i):
    d=0;q=False;e=False
    for j in range(i,len(s)):
        c=s[j]
        if q:
            if e:e=False
            elif c=='\\':e=True
            elif c=='"':q=False
            continue
        if c=='"':q=True
        elif c=='{':d+=1
        elif c=='}':
            d-=1
            if d==0:return j+1
def bbox(b):
    ps=PLANE.findall(b)
    if len(ps)<4:return None
    pts=[tuple(float(v) for v in t.split()) for tri in ps for t in tri]
    return (min(x[0] for x in pts),max(x[0] for x in pts),min(x[1] for x in pts),max(x[1] for x in pts),min(x[2] for x in pts),max(x[2] for x in pts))
for m in re.finditer(r'\bsolid\s*\{',src):
    st=m.start(); en=bend(src,src.index('{',st)); bb=bbox(src[st:en])
    if not bb:continue
    if bb[0] < -2800 and bb[1] > -2960 and bb[2] < -200 and bb[3] > -350 and bb[4] < 550 and bb[5] > 350:
        ids=ID.search(src[st:en]); print(ids.group(1) if ids else '?', [round(v,1) for v in bb])
