# -*- coding: utf-8 -*-
"""复核：全量模型（太阳含遮挡 + 环境 + 点光）预测值落在"环境地板"的帧，能否当黑帧闸门。"""
import json, numpy as np
d=json.load(open(r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin8\irr_validate.json",encoding="utf-8"))
P=np.array([p for p,_,_ in d["pairs"]]); O=np.array([o for _,o,_ in d["pairs"]])
dark=O<40
print("n=%d dark=%d pred %.1f..%.1f"%(len(P),dark.sum(),P.min(),P.max()))
floor=np.percentile(P,10)
print("pred 的 p10 = %.1f（≈环境地板）"%floor)
for tau in (30,32,35,40,45,50):
    p=P<tau
    print("  pred<%-3s 判黑%3d 命中%2d/15 误判%3d"%(tau,p.sum(),int((p&dark).sum()),int((p&~dark).sum())))
print("预测最低 20 帧的实测 obs:",np.round(np.sort(O)[:20],1))
