# -*- coding: utf-8 -*-
"""D2_08 / D3_05 两栋楼的玻璃立面 brush 精确 bbox（下一步做真开口的目标清单）"""
import sys, numpy as np
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import brush_faces as BF
VMF = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin11fix\golden_medium_wall_pin12.vmf"
br = BF.parse_faces(VMF)
print("D2_08 楼群（1280-1305）")
for i in range(1280, 1308):
    b = br[i]; P = np.vstack([f["pts"] for f in b["faces"]])
    mats = sorted(set(f["mat"] for f in b["faces"]))
    glass = sum(f["area"] for f in b["faces"] if f["mat"] == "coord2map/window_glass")
    tot = sum(f["area"] for f in b["faces"])
    print("  #%-5d x[%8.2f,%8.2f] y[%8.2f,%8.2f] z[%7.2f,%7.2f] 玻璃面%6.0f/总%6.0f  %s"
          % (i, P[:,0].min(), P[:,0].max(), P[:,1].min(), P[:,1].max(), P[:,2].min(), P[:,2].max(),
             glass, tot, mats))
print("\nD3_05 楼群（1455-1485）")
for i in range(1455, 1486):
    b = br[i]; P = np.vstack([f["pts"] for f in b["faces"]])
    mats = sorted(set(f["mat"] for f in b["faces"]))
    glass = sum(f["area"] for f in b["faces"] if f["mat"] == "coord2map/window_glass")
    tot = sum(f["area"] for f in b["faces"])
    print("  #%-5d x[%8.2f,%8.2f] y[%8.2f,%8.2f] z[%7.2f,%7.2f] 玻璃面%6.0f/总%6.0f  %s"
          % (i, P[:,0].min(), P[:,0].max(), P[:,1].min(), P[:,1].max(), P[:,2].min(), P[:,2].max(),
             glass, tot, mats))
