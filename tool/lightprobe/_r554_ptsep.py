# -*- coding: utf-8 -*-
"""在已算好的 pt_gate_pin8.json 上找能把 15 张黑帧与其余 117 张分开的量。"""
import json, numpy as np
d=json.load(open(r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin8\pt_gate_pin8.json",encoding="utf-8"))
rows=d["rows"]
O=np.array([r["obs"] for r in rows]); M=np.array([r["pt_mean"] for r in rows])
mi=np.array([r["pt_min"] for r in rows])
dark=O<40
print("n=%d dark=%d"%(len(O),dark.sum()))
for name,A in (("pt_mean",M),("pt_min",mi)):
    print("%s: dark max=%.2f  lit min=%.2f p5=%.2f"%(name,A[dark].max(),A[~dark].min(),np.percentile(A[~dark],5)))
    for tau in (0.05,0.5,1,2,5):
        p=A<tau
        print("   τ=%-5s 判黑%3d 命中%2d/15 误判%3d"%(tau,p.sum(),int((p&dark).sum()),int((p&~dark).sum())))
# 组合：只用 pt_mean，但按"帧内落点里有多少比例是黑的"需要逐点数据，这里先看可分性
print("\n最亮 5 帧 pt_mean:",np.round(np.sort(M)[-5:],1))
print("dark 帧 pt_mean 明细:",np.round(np.sort(M[dark]),2))
