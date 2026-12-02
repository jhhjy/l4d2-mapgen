from pathlib import Path
import re
p=Path("maps/campaign/wheat_c1.vmf"); t=p.read_text(encoding="utf-8",errors="ignore")
blocks=re.findall(r'(?m)^entity\s*\{[\s\S]*?^\}',t)
pts=[]
for b in blocks:
 if 'wheat_field_s01.mdl' in b:
  m=re.search(r'"origin"\s+"([^"]+)"',b)
  if m:
   x,y,z=map(float,m.group(1).split()); pts.append((x,y))
# greedy cluster by distance 300
clusters=[]
for x,y in pts:
 for c in clusters:
  if abs(x-c["cx"])<400 and abs(y-c["cy"])<400:
   c["pts"].append((x,y)); c["cx"]=sum(p[0] for p in c["pts"])/len(c["pts"]); c["cy"]=sum(p[1] for p in c["pts"])/len(c["pts"]); break
 else:
  clusters.append({"cx":x,"cy":y,"pts":[(x,y)]})
for c in sorted(clusters,key=len,reverse=True):
 ps=c["pts"]
 print(len(ps),"bbox",round(min(p[0] for p in ps)),round(max(p[0] for p in ps)),round(min(p[1] for p in ps)),round(max(p[1] for p in ps)),"center",round(c["cx"]),round(c["cy"]))
