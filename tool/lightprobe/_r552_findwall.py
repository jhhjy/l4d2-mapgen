# -*- coding: utf-8 -*-
"""定位 D3_01前 的墙：打印该机位 forward 射线命中的面（材质/法线/面积/所属 solid），并列出地图里可用的相关材质名。"""
import sys, json, math, re
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import numpy as np, brush_faces as BF, raycast_fast as RF, raycast_irr as RI
VMF=r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin11\golden_medium_wall_pin11.vmf"
SHOTS=r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\shots_v6"
cams=[]
for i in range(1,6):
    p=SHOTS+r"\pin8_216_b%d.json"%i
    cams+=json.load(open(p,encoding='utf-8'))["cameras"]
c=[x for x in cams if x["tag"]=="D3_01" and x["dir"]=="前"][0]
print("D3_01前:",c["origin"],"yaw",c["yaw"],"pitch",c["pitch"])
brushes=BF.parse_faces(VMF)
BR,cells,cell,bbox,_=RF.load(VMF)
o=np.array(c["origin"],float)
from collections import Counter
hits=Counter()
for (yy,pp) in RI.view_rays(o,c["yaw"],c["pitch"],37.5,23.346,12,7):
    d=RI.dir_from_yaw_pitch(yy,pp)
    r=RF.cast(BR,cells,cell,o,d)
    if r: hits[(r[1],r[2])]+=1
for (bi,fi),n in hits.most_common(6):
    f=brushes[bi]["faces"][fi]
    print("  solid#%d face#%d 命中 %d 次  面积=%.0f  n=%s  z=%.0f..%.0f mat=%s"%(
        bi,fi,n,f["area"],np.round(f["n"],2),f["zmin"],f["zmax"],f["mat"]))
    print("       centroid=%s  pts=%s"%(np.round(f["centroid"],1), np.round(f["pts"],0).tolist()[:6]))
txt=open(VMF,'rb').read().decode('utf-8','replace')
mats=sorted(set(re.findall(r'"material"\s+"([^"]+)"',txt)))
print("\n材质总数 %d"%len(mats))
for kw in ("glass","window","brick","concrete","shop","wood","metal","grime","dirt","sign","stain"):
    sel=[m for m in mats if kw in m.lower()]
    print("  含 %-8s: %s"%(kw,sel[:8]))
