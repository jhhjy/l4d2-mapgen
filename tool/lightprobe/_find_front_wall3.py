# -*- coding: utf-8 -*-
import sys, numpy as np
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import brush_faces as BF
p=r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin11fix\golden_medium_wall_pin12.vmf"
br=BF.parse_faces(p)
for i in (877,882,883):
    print("=== brush %d ==="%i)
    for f in br[i]["faces"]:
        print("  mat=%-28s n=%s area=%.0f"%(f["mat"],np.round(f["n"],2),f["area"]))
