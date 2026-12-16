import sys, numpy as np
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import verify_r552_facade as V
import make_r552_facade as M
txt=open(V.VMF,"rb").read().decode("latin-1")
# 逐个 solid：compare boxes_from_vmf 结果 vs bbox_of_sides
import re
boxes=[]
side_bb=[]
for s,e in M.solid_spans(txt):
    sides=M.parse_sides(txt[s:e])
    if len(sides)!=6: continue
    side_bb.append(M.bbox_of_sides(sides))
side_bb=np.array(side_bb)
allb=V.boxes_from_vmf(txt)
print("6 面刷子 %d；还原出 %d 个盒" % (len(side_bb), len(allb)))
# 用集合近似：把 side_bb 也按同规则过滤（轴对齐）
ok=side_bb[(np.abs(side_bb[:,1]-side_bb[:,0])>0)&(np.abs(side_bb[:,3]-side_bb[:,2])>0)&(np.abs(side_bb[:,5]-side_bb[:,4])>0)]
print("非退化 6 面 %d" % len(ok))
d=[]
for b in ok[:3000]:
    k=np.abs(allb-b).max(axis=1)
    d.append(k.min())
d=np.array(d)
print("还原盒与 side_bbox 的最大偏差：中位 %.3f / p90 %.3f / max %.3f ；>0.5 的比例 %.3f" % (np.median(d), np.percentile(d,90), d.max(), (d>0.5).mean()))
