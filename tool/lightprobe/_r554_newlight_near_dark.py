# -*- coding: utf-8 -*-
"""R554 附带核查：21 盏新灯到底落没落在 7 个黑帧机位附近。
如果没落在附近，那 pin9 对黑帧的作用就只来自"6 盏兜底灯恢复无限远"，不是新增路灯。
"""
import math, re
DST = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin9\golden_medium_wall_pin9.vmf"
SRC = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin8\golden_medium_wall_pin8.vmf"
def ent(t):
    out=[]
    for m in re.finditer(r'\bentity\s*\{', t):
        s=t.index('{',m.start()); d=0
        for i in range(s,len(t)):
            if t[i]=='{': d+=1
            elif t[i]=='}':
                d-=1
                if d==0: out.append(t[s:i+1]); break
    return out
def kv(b,k):
    m=re.search(r'"%s"\s+"([^"]*)"'%k,b); return m.group(1).strip() if m else None
def lights(t):
    r=[]
    for b in ent(t):
        if kv(b,'classname') in ('light','light_spot'):
            o=kv(b,'origin'); p=tuple(float(x) for x in o.split()[:3])
            r.append((p,kv(b,'_light'),kv(b,'_distance')))
    return r
L9=lights(open(DST,'rb').read().decode('utf-8','replace'))
L8=lights(open(SRC,'rb').read().decode('utf-8','replace'))
p8={l[0] for l in L8}
new=[l for l in L9 if l[0] not in p8]
FB=[l for l in L9 if l[1]=='255 240 210 20']
dark=[(1812.5,75.0,502.0),(-2950.0,875.0,334.0),(3050.0,1150.0,484.0),
      (3450.0,0.0,471.8),(2787.5,-2175.0,439.0),(3850.0,-2312.5,438.0),
      (2000.0,-4587.5,430.0)]
print("新灯 21 盏位置：")
for p,c,d in new: print("   ",p,c,d)
print("\n7 个黑帧机位 → 最近新灯 / 最近兜底灯：")
for c in dark:
    dn=min((math.dist(c,p),p) for p,_,_ in new)
    dfb=min((math.dist(c,p),p) for p,_,_ in FB)
    print("   cam%-28s 新灯 %7.1f u %s   兜底 %7.1f u" % (c,dn[0],dn[1],dfb[0]))
