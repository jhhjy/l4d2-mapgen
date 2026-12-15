# -*- coding: utf-8 -*-
"""快慢两版射线的一致性 + 速度对比（同一批 200 条射线）"""
import sys, time
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import numpy as np, raycast_fast as RF, raycast_irr as RI
VMF=r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin8\golden_medium_wall_pin8.vmf"
t0=time.time(); BR,cells,cell,bbox,brushes=RF.load(VMF); print("load %.1fs  BR=%s"%(time.time()-t0, BR.shape))
# 慢版
t0=time.time(); bs=RI.parse_brushes(VMF); grid=RI.Grid(bs); print("慢版载入 %.1fs"%(time.time()-t0))
rng=np.random.default_rng(7)
same=0; diff=0; tot=0
t0=time.time()
for _ in range(200):
    o=np.array([rng.uniform(-4000,4000),rng.uniform(-4000,4000),rng.uniform(150,600)])
    yaw=rng.uniform(0,360); pitch=rng.uniform(-20,10)
    d=RI.dir_from_yaw_pitch(yaw,pitch)
    a=RF.cast(BR,cells,cell,o,d)
    b=RI.ray_hit(grid,o,d)
    tot+=1
    if (a is None)!=(b is None): diff+=1
    elif a and b and abs(a[0]-b[0])<1.0: same+=1
    else: diff+=1
tf=time.time()-t0
print("200 条：一致 %d  不一致 %d  快版均 %.2f ms/条"%(same,diff,tf/200*1000))
