# -*- coding: utf-8 -*-
"""查看玻璃三明治的另两层（facade_concrete / urban_glass_03）各是哪块板、尺寸多大"""
import sys, numpy as np
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import brush_faces as BF
VMF = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin11fix\golden_medium_wall_pin12.vmf"
br = BF.parse_faces(VMF)
for rng, tag in ((range(1595,1620),"urban_glass_03"), (range(4200,4215),"facade_concrete"), (range(4470,4482),"facade_concrete(D3)")):
    print("=== %s ==="%tag)
    for i in rng:
        if i>=len(br): break
        b=br[i]; P=np.vstack([f["pts"] for f in b["faces"]])
        mats=sorted(set(f["mat"] for f in b["faces"]))
        print("  #%-5d x[%9.2f,%9.2f] y[%9.2f,%9.2f] z[%8.2f,%8.2f] %s"
              %(i,P[:,0].min(),P[:,0].max(),P[:,1].min(),P[:,1].max(),P[:,2].min(),P[:,2].max(),mats))
