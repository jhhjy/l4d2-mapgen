# -*- coding: utf-8 -*-
"""单独测快版：216 机位 × 48×27 需要多久（抽 1 机位外推）。"""
import sys, time, json
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import numpy as np, raycast_fast as RF, raycast_irr as RI
VMF=r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin8\golden_medium_wall_pin8.vmf"
BR,cells,cell,bbox,brushes=RF.load(VMF)
plan=json.load(open(r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\shots_v6\pin8_216_b1.json",encoding='utf-8'))
c=plan["cameras"][0]; o=np.array(c["origin"],float)
rays=RI.view_rays(o,c["yaw"],c["pitch"],37.5,23.346,48,27)
t0=time.time(); n=0
for (yy,pp) in rays:
    d=RI.dir_from_yaw_pitch(yy,pp)
    if RF.cast(BR,cells,cell,o,d): n+=1
el=time.time()-t0
print("1 机位 %d 条射线 命中 %d  用时 %.2fs → 216 机位约 %.1f 分钟"%(len(rays),n,el,el*216/60))
