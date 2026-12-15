# -*- coding: utf-8 -*-
import sys, numpy as np
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import brush_faces as BF
p=r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin11fix\golden_medium_wall_pin12.vmf"
br=BF.parse_faces(p)
print("brush 总数", len(br))
# 找接近 y=1467.59 附近薄板、x 范围在 -4800..-3600 的
for i,b in enumerate(br):
    P=np.vstack([f["pts"] for f in b["faces"]])
    x0,x1,y0,y1,z0,z1=P[:,0].min(),P[:,0].max(),P[:,1].min(),P[:,1].max(),P[:,2].min(),P[:,2].max()
    if -4900<x0 and x1<-3500 and 700<y0<1600 and (y1-y0)<40 and -400<z0<700:
        mats=sorted(set(f["mat"] for f in b["faces"]))
        print(i, "x[%.2f,%.2f] y[%.2f,%.2f] z[%.2f,%.2f]"%(x0,x1,y0,y1,z0,z1), mats)
