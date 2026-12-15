# -*- coding: utf-8 -*-
import sys, numpy as np
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import brush_faces as BF
p=r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin11fix\golden_medium_wall_pin12.vmf"
br=BF.parse_faces(p)
# 返回墙：x 薄板 在 -3720..-3660，y 跨度大
print("--- 候选返回墙（x 薄、y 跨度>200、z 200..700）---")
for i,b in enumerate(br):
    P=np.vstack([f["pts"] for f in b["faces"]])
    x0,x1,y0,y1,z0,z1=P[:,0].min(),P[:,0].max(),P[:,1].min(),P[:,1].max(),P[:,2].min(),P[:,2].max()
    if (x1-x0)<40 and -3760<x0<-3640 and (y1-y0)>200 and 150<z0<700:
        print(i,"x[%.2f,%.2f] y[%.2f,%.2f] z[%.2f,%.2f]"%(x0,x1,y0,y1,z0,z1),sorted(set(f["mat"] for f in b["faces"])))
print("--- 883 精确 bbox ---")
b=br[883]; P=np.vstack([f["pts"] for f in b["faces"]])
print("x[%.2f,%.2f] y[%.2f,%.2f] z[%.2f,%.2f]"%(P[:,0].min(),P[:,0].max(),P[:,1].min(),P[:,1].max(),P[:,2].min(),P[:,2].max()))
for f in b["faces"]:
    print("  mat=%-28s n=%s zmin=%.1f zmax=%.1f"%(f["mat"],np.round(f["n"],2),f["zmin"],f["zmax"]))
print("--- 882 面材质 ---")
b=br[882]
for f in b["faces"]:
    print("  mat=%-28s n=%s zmin=%.1f zmax=%.1f"%(f["mat"],np.round(f["n"],2),f["zmin"],f["zmax"]))
