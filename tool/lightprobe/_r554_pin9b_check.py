# -*- coding: utf-8 -*-
"""pin9b 结构与覆盖回读：结构必须与 pin9 一致（只多灯），并给出对 7 个黑帧机位的改善。"""
import math, re
P9  = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin9\golden_medium_wall_pin9.vmf"
P9B = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin9b\golden_medium_wall_pin9b.vmf"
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
            r.append((tuple(float(x) for x in kv(b,'origin').split()[:3]), kv(b,'_light'), kv(b,'_distance')))
    return r
for name,p in (("pin9",P9),("pin9b",P9B)):
    t=open(p,'rb').read().decode('utf-8','replace')
    print("%-6s size=%-9d solid=%-5d side=%-6d braces=%+d quotes>4=%d lights=%d" % (
        name, len(open(p,'rb').read()), len(re.findall(r'^\s*solid\s*$',t,re.M)),
        len(re.findall(r'^\s*side\s*$',t,re.M)), t.count('{')-t.count('}'),
        sum(1 for l in t.splitlines() if l.count('"')>4), len(lights(t))))
L9=lights(open(P9,'rb').read().decode('utf-8','replace'))
L9B=lights(open(P9B,'rb').read().decode('utf-8','replace'))
dark=[(1812.5,75.0,502.0),(-2950.0,875.0,334.0),(3050.0,1150.0,484.0),
      (3450.0,0.0,471.8),(2787.5,-2175.0,439.0),(3850.0,-2312.5,438.0),(2000.0,-4587.5,430.0)]
print("\n黑帧机位 → 最近灯距离 pin9 / pin9b（reach 分别 380/600）:")
ok9=ok9b=0
for c in dark:
    d9=min(math.dist(c,p) for p,_,_ in L9)
    d9b=min(math.dist(c,p) for p,_,_ in L9B)
    if d9<380: ok9+=1
    if d9b<600: ok9b+=1
    print("   cam%-26s %7.1f / %7.1f" % (c,d9,d9b))
print("reach 内命中: pin9 %d/7   pin9b %d/7" % (ok9, ok9b))
