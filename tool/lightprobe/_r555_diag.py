# -*- coding: utf-8 -*-
"""诊断：pin10 为什么 lit_frac 只有 0.289 —— 未覆盖的落点是什么面、离灯多远。"""
import sys, json, os, math
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import numpy as np, raycast_fast as RF, raycast_irr as RI
VMF=r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin10\golden_medium_wall_pin10.vmf"
BR,cells,cell,bbox,brushes=RF.load(VMF)
lights=RI.parse_lights(VMF); Lpos=np.array([l[0] for l in lights])
print("灯=%d"%len(lights))
SHOTS=r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\shots_v6"
cams=[]
for i in range(1,6):
    p=os.path.join(SHOTS,"pin8_216_b%d.json"%i)
    if os.path.exists(p): cams+=json.load(open(p,encoding='utf-8'))["cameras"]
H=[]; NZ=[]
for c in cams:
    o=np.array(c["origin"],float)
    for (yy,pp) in RI.view_rays(o,c["yaw"],c["pitch"],37.5,23.346,48,27):
        d=RI.dir_from_yaw_pitch(yy,pp)
        r=RF.cast(BR,cells,cell,o,d)
        if r:
            H.append(o+d*r[0])
            n=BR[r[1]][r[2],:3]
            NZ.append(abs(n[2]))
H=np.array(H); NZ=np.array(NZ)
d2=((H[:,None,:]-Lpos[None,:,:])**2).sum(axis=2); dmin=np.sqrt(d2.min(axis=1))
lit=dmin<380
print("总落点 %d，lit_frac=%.3f"%(len(H),lit.mean()))
for name,m in (("地面(nz>0.7)",NZ>0.7),("竖直(<=0.3)",NZ<=0.3),("斜面(其它)",(NZ>0.3)&(NZ<=0.7))):
    if m.sum():
        print("  %-12s 像素 %6d 占 %4.1f%%  lit_frac=%.3f  未覆盖的 dmin 中位=%.0f"%(
            name,m.sum(),100*m.mean(),lit[m].mean(),np.median(dmin[m&~lit]) if (m&~lit).any() else 0))
print("\n未覆盖落点的 dmin 分布: p10=%.0f p50=%.0f p90=%.0f"%tuple(np.percentile(dmin[~lit],[10,50,90])))
# 需要多少灯：按 400u 体素统计未覆盖落点，逐格补（贪心）
un=H[~lit]
print("未覆盖落点 %d"%len(un))
cellv=400.0
keys={}
for p in un:
    k=(int(math.floor(p[0]/cellv)),int(math.floor(p[1]/cellv)),int(math.floor(p[2]/cellv)))
    keys[k]=keys.get(k,0)+1
need=sum(1 for v in keys.values() if v>=10)
print("含 >=10 个未覆盖落点的 400u 体素 = %d 个（要覆盖到 90%% 起码的量级）" % need)
