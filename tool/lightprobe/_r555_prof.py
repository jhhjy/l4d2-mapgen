# -*- coding: utf-8 -*-
"""性能剖析：候选 brush 数、格子数、单条耗时分解。"""
import sys, time, math
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import numpy as np, raycast_fast as RF, raycast_irr as RI
VMF=r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin8\golden_medium_wall_pin8.vmf"
BR,cells,cell,bbox,brushes=RF.load(VMF)
print("cells=%d  BR=%s"%(len(cells),BR.shape))
print("每格 brush 数: p50=%.0f p95=%.0f max=%d"%(
    np.percentile([len(v) for v in cells.values()],50),
    np.percentile([len(v) for v in cells.values()],95),
    max(len(v) for v in cells.values())))
o=np.array([-1037.5,-1862.5,567.0]); yaw,pitch=315.0,4.0
cs=[]; ids=[]
t0=time.time()
for (yy,pp) in RI.view_rays(o,yaw,pitch,37.5,23.346,8,5):
    d=RI.dir_from_yaw_pitch(yy,pp)
    cl=RF._cells_along(o,d,cell,20000.0)
    s=set()
    for k in cl:
        g=cells.get(k)
        if g: s.update(g)
    cs.append(len(cl)); ids.append(len(s))
print("8x5 射线: 格子 p50=%.0f 候选 brush p50=%.0f max=%d  用时 %.2fs"%(np.median(cs),np.median(ids),max(ids),time.time()-t0))
