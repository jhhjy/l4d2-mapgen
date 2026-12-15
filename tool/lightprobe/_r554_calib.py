# -*- coding: utf-8 -*-
"""线性标定后复核闸门：obs ≈ a*pred + b，再看"预测 mean<40"能不能挑出黑帧。"""
import json, numpy as np
d=json.load(open(r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin8\irr_validate.json",encoding="utf-8"))
P=np.array([p for p,_,_ in d["pairs"]]); O=np.array([o for _,o,_ in d["pairs"]])
A=np.vstack([P,np.ones_like(P)]).T
coef,_,_,_=np.linalg.lstsq(A,O,rcond=None)
a,b=coef
Ph=a*P+b
print("标定: obs = %.4f*pred + %.2f"%(a,b))
r=np.corrcoef(Ph,O)[0,1]
print("标定后 r=%.3f  RMSE=%.1f"%(r,float(np.sqrt(((Ph-O)**2).mean()))))
dark=O<40
for tau in (35,40,45,50):
    p=Ph<tau
    print("  标定预测<%-3s 判黑%3d 命中%2d/15 误判%3d"%(tau,p.sum(),int((p&dark).sum()),int((p&~dark).sum())))
print("真实 obs<50 帧数:",int((O<50).sum()))
print("标定预测最低 20:",np.round(np.sort(Ph)[:20],1))
json.dump({"a":float(a),"b":float(b),"r":float(r)},open(r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin8\irr_calib.json","w"),indent=1)
