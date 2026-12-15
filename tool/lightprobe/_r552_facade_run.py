# -*- coding: utf-8 -*-
"""列出 D3_01前 那面外墙（y≈1468、法线 -Y、砖）的整条 run，以及每个 panel 的 bbox/厚度。"""
import sys, json
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import numpy as np, brush_faces as BF
VMF=r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin11\golden_medium_wall_pin11.vmf"
brushes=BF.parse_faces(VMF)
rows=[]
for bi,b in enumerate(brushes):
    for fi,f in enumerate(b["faces"]):
        n=f["n"]
        if abs(n[1]+1)<0.05 and abs(f["centroid"][1]-1468)<3 and "brick" in f["mat"]:
            pts=f["pts"]
            rows.append((bi,fi,pts[:,0].min(),pts[:,0].max(),f["zmin"],f["zmax"],f["area"]))
print("同类砖面 %d 个"%len(rows))
for r in sorted(rows,key=lambda t:t[2]):
    print("  solid#%d face#%d x[%.0f,%.0f] z[%.0f,%.0f] area=%.0f"%(r[0],r[1],r[2],r[3],r[4],r[5],r[6]))
# solid#882 / 883 的完整 bbox 与面数
for bi in (882,883):
    fs=brushes[bi]["faces"]
    P=np.vstack([f["pts"] for f in fs])
    print("\nsolid#%d 面数=%d bbox x[%.0f,%.0f] y[%.0f,%.0f] z[%.0f,%.0f]"%(
        bi,len(fs),P[:,0].min(),P[:,0].max(),P[:,1].min(),P[:,1].max(),P[:,2].min(),P[:,2].max()))
    for fi,f in enumerate(fs):
        print("   face#%d n=%s area=%.0f mat=%s"%(fi,np.round(f["n"],2),f["area"],f["mat"]))
