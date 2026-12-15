# -*- coding: utf-8 -*-
"""调试：打印 VMF 第 0 个 solid 的全部 side（原始三点、法线、d）与多边形结果。"""
import sys, re
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import numpy as np, brush_faces as BF
VMF=r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin8\golden_medium_wall_pin8.vmf"
buf=open(VMF,'rb').read()
m=list(re.finditer(rb'(?m)^[ \t]*solid[ \t]*\r?$', buf))[0]
s=buf.index(b"{", m.end()); d=0; i=s
while i<len(buf):
    if buf[i:i+1]==b"{": d+=1
    elif buf[i:i+1]==b"}":
        d-=1
        if d==0: break
    i+=1
blk=buf[s:i+1]
k=0
for sm in re.finditer(rb'side\s*\{(.*?)\n\t\}', blk, re.S):
    sb=sm.group(1)
    pm=re.search(rb'"plane"\s+"\s*\(([^)]+)\)\s*\(([^)]+)\)\s*\(([^)]+)\)', sb)
    p=[np.array([float(x) for x in g.split()]) for g in pm.groups()]
    n=np.cross(p[1]-p[0],p[2]-p[0]); n/=np.linalg.norm(n)
    dd=float(n@p[0])
    print("side%d n=%s d=%.2f  tri=%s"%(k,np.round(n,3),dd,[np.round(q,1).tolist() for q in p]))
    k+=1
print("side 数=",k)
bs=BF.parse_faces(VMF)
print("brush0: sides=%d faces=%d"%(bs[0]["sides"],len(bs[0]["faces"])))
for f in bs[0]["faces"]:
    print("   n=%s area=%.0f z=%0.1f..%0.1f mat=%s"%(np.round(f["n"],2),f["area"],f["zmin"],f["zmax"],f["mat"]))
