# -*- coding: utf-8 -*-
"""两段式闸门：黑帧 = 太阳项≈0 且 点光项≈0。两份 json 按文件名 join。"""
import json, numpy as np
iv=json.load(open(r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin8\irr_validate.json",encoding="utf-8"))
pg=json.load(open(r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin8\pt_gate_pin8.json",encoding="utf-8"))
A0=92.0/255.0*0.55*255.0                       # 环境地板（与 irr_validate 同口径）
pred={f:(p,o) for p,o,f in iv["pairs"]}
rows=pg["rows"]
sun=[]; pt=[]; obs=[]; f=[]
for r in rows:
    k=r["file"]
    if k not in pred: continue
    p,o=pred[k]
    sun.append(p-A0-r["pt_mean"]); pt.append(r["pt_mean"]); obs.append(o); f.append(k)
sun=np.array(sun); pt=np.array(pt); obs=np.array(obs); dark=obs<40
print("join %d 帧 dark=%d  A0=%.1f"%(len(obs),dark.sum(),A0))
print("sun 项: dark 最大 %.1f / 非dark 最小 %.1f"%(sun[dark].max(),sun[~dark].min()))
print("pt  项: dark 最大 %.1f / 非dark 最小 %.1f"%(pt[dark].max(),pt[~dark].min()))
for ts in (5,10,20):
  for tp in (15,30):
    m=(sun<ts)&(pt<tp)
    print("  sun<%-3s & pt<%-3s → 判黑%3d 命中%2d/15 误判%3d"%(ts,tp,m.sum(),int((m&dark).sum()),int((m&~dark).sum())))
