import re, numpy as np, sys
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
txt = open(r"D:\L4D2_Work\_r526\pending\_r552_facade_pin43\golden_medium_wall_facade_pin43.vmf","rb").read().decode("latin-1")
ms = list(re.finditer(r'(?m)^[ \t]*solid[ \t]*\r?$', txt))
print("solid 行数", len(ms))
m = ms[100]
s = txt.index("{", m.end())
d=0; i=s
while i < len(txt):
    c=txt[i]
    if c=="{": d+=1
    elif c=="}":
        d-=1
        if d==0: break
    i+=1
blk = txt[s:i+1]
planes = re.findall(r'"plane"\s+"\s*\(([^)]+)\)\s*\(([^)]+)\)\s*\(([^)]+)\)', blk)
print("planes", len(planes))
for g in planes:
    tri=[[float(x) for x in q.split()] for q in g]
    n=np.cross(np.array(tri[1])-np.array(tri[0]), np.array(tri[2])-np.array(tri[0]))
    ln=np.linalg.norm(n); n=n/ln
    print("  n=", np.round(n,4), " tri0=", np.round(tri[0],2))
