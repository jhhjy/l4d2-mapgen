# -*- coding: utf-8 -*-
"""列出 merge 后所有新 ID 面。"""
import re
from pathlib import Path
P=Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r258_after_merge_nodup_export.txt")
t=P.read_text(encoding="utf-8",errors="ignore")
def be(s,ob):
 d=0;q=False;esc=False
 for i in range(ob,len(s)):
  c=s[i]
  if q:
   if esc:esc=False
   elif c=='\\':esc=True
   elif c=='"':q=False
   continue
  if c=='"':q=True
  elif c=='{':d+=1
  elif c=='}':
   d-=1
   if d==0:return i+1
for m in re.finditer(r'\n\t"([0-9]+)"\n\t\{',t):
 aid=int(m.group(1))
 if aid<10000:continue
 ob=t.index("{",m.start());e=be(t,ob);b=t[m.start():e]
 def c(tag):
  mm=re.search(rf'"{tag}"\s*\{{(.*?)\}}',b,re.S)
  if not mm:return None
  d=dict(re.findall(r'"(x|y|z)"\s*"(-?[0-9.]+)"',mm.group(1)))
  return tuple(float(d[k]) for k in "xyz")
 print(aid,c("NorthWest"),c("SouthEast"))
