# -*- coding: utf-8 -*-
import sys, numpy as np
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import brush_faces as BF
p=r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin11fix\golden_medium_wall_pin12.vmf"
br=BF.parse_faces(p)
for i in (3539,368,869,870,874,867,868):
    if i>=len(br): continue
    b=br[i]; P=np.vstack([f["pts"] for f in b["faces"]])
    print(i,"x[%.2f,%.2f] y[%.2f,%.2f] z[%.2f,%.2f]"%(P[:,0].min(),P[:,0].max(),P[:,1].min(),P[:,1].max(),P[:,2].min(),P[:,2].max()),
          sorted(set(f["mat"] for f in b["faces"])))
# 找 x 在 -3700..-3600 且 y 覆盖 897..1412 的所有 brush
print("--- x>-3705 且 y 覆盖 1000..1400 的 brush ---")
for i,b in enumerate(br):
    P=np.vstack([f["pts"] for f in b["faces"]])
    x0,x1,y0,y1,z0,z1=P[:,0].min(),P[:,0].max(),P[:,1].min(),P[:,1].max(),P[:,2].min(),P[:,2].max()
    if -3705<x1<(-3400) and y0<1000 and y1>1400 and -100<z0<700:
        print(i,"x[%.2f,%.2f] y[%.2f,%.2f] z[%.2f,%.2f]"%(x0,x1,y0,y1,z0,z1),sorted(set(f["mat"] for f in b["faces"])))
