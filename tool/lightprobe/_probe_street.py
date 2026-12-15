# -*- coding: utf-8 -*-
import sys, numpy as np
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import raycast_fast as RF
p=r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin11fix\golden_medium_wall_pin12.vmf"
BR,cells,cell,bbox,brushes=RF.load(p)
def probe(o,d,label):
    r=RF.cast_ex(brushes,BR,cells,cell,np.array(o,float),np.array(d,float))
    if r is None: print("  %-24s 无命中"%label); return
    t,bid,fidx,mat=r
    print("  %-24s t=%.1f 命中 brush%d mat=%s"%(label,t,bid,mat))
print("--- 877 两面外法向探测（点取墙面中心略外）---")
c=( -3689.63, 1154.3, 428.0 )
probe((c[0]+2,c[1],c[2]),(1,0,0),"+x 方向（从墙面往 +x）")
probe((c[0]-2,c[1],c[2]),(-1,0,0),"-x 方向（从墙面往 -x）")
print("--- 882 街面探测 ---")
c=( -4517.8, 1468.6, 422.0 )
probe((c[0],c[1]-2,c[2]),(0,-1,0),"-y 方向（往街）")
probe((c[0],c[1]+2,c[2]),(0,1,0),"+y 方向（往室内）")
