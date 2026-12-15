# -*- coding: utf-8 -*-
"""看 y≈1468 这条立面上所有的面（不限材质），确定"这栋楼"的完整外墙 run。"""
import sys
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import numpy as np, brush_faces as BF
VMF=r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin11\golden_medium_wall_pin11.vmf"
brushes=BF.parse_faces(VMF)
rows=[]
for bi,b in enumerate(brushes):
    for fi,f in enumerate(b["faces"]):
        if abs(abs(f["n"][1])-1)>0.05: continue
        if not (1460<=f["centroid"][1]<=1490): continue
        if not (f["zmax"]>300 and f["zmin"]<600): continue
        pts=f["pts"]
        rows.append((bi,fi,f["n"][1],pts[:,0].min(),pts[:,0].max(),f["zmin"],f["zmax"],f["mat"]))
print("%-10s %-6s %-6s %-16s %-14s %s"%("solid","face","ny","x范围","z范围","材质"))
for r in sorted(rows,key=lambda t:t[3]):
    print("solid#%-4d face#%-2d %+.2f  x[%7.0f,%7.0f] z[%5.0f,%5.0f] %s"%(r[0],r[1],r[2],r[3],r[4],r[5],r[6],r[7]))
print("\n共 %d 面"%len(rows))
