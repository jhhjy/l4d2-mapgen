# -*- coding: utf-8 -*-
"""面提取自检 v3：合成 box 正确性 + 真图面数/面积合理性。"""
import sys, time
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import numpy as np, brush_faces as BF
# 合成盒：100x200x300 于原点
box_planes=[(np.array([1.,0,0]),100.),(np.array([-1.,0,0]),0.),(np.array([0,1.,0]),200.),
            (np.array([0,-1.,0]),0.),(np.array([0,0,1.]),300.),(np.array([0,0,-1.]),0.)]
P=np.array([[*(p[0]),p[1]] for p in box_planes])
pts=BF._polygon(P,0)
print("合成盒 面x=100 顶点数=%d 面积=%.0f（应为 4 / 200*300=60000）"%(len(pts), 0.5*np.linalg.norm(np.cross(pts[1]-pts[0],pts[2]-pts[0]))+0.5*np.linalg.norm(np.cross(pts[2]-pts[0],pts[3]-pts[0]))))
VMF=r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin8\golden_medium_wall_pin8.vmf"
t0=time.time(); bs=BF.parse_faces(VMF); el=time.time()-t0
nf=sum(len(b["faces"]) for b in bs); ns=sum(b["sides"] for b in bs)
print("brush=%d side=%d 提出面=%d (%.1f%%) 用时 %.1fs"%(len(bs),ns,nf,100*nf/ns,el))
a=np.array([f["area"] for b in bs for f in b["faces"]])
print("面积: p50=%.0f p99=%.0f max=%.0f  >1e7 的面 %d"%(np.percentile(a,50),np.percentile(a,99),a.max(),int((a>1e7).sum())))
v=[f for b in bs for f in b["faces"] if abs(f["n"][2])<0.3 and f["area"]>=20000 and f["area"]<1e7]
print("竖直面 area∈[2e4,1e7): %d"%len(v))
print("面数不足 side 的 brush: %d"%(sum(1 for b in bs if len(b["faces"])<b["sides"])))
