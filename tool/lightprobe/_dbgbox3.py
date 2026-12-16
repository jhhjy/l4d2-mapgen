import sys, re, numpy as np
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import make_r552_facade as M
txt=open(M.BASE,"rb").read().decode("latin-1")
spans=M.solid_spans(txt)
bad=0; okn=0; worst=[]
for si,(s,e) in enumerate(spans):
    blk=txt[s:e]
    sides=M.parse_sides(blk)
    if len(sides)!=6: continue
    vals=[set(),set(),set()]; axisok=True
    for sd in sides:
        n=sd["n"]; a=int(np.argmax(np.abs(n)))
        if abs(abs(n[a])-1.0)>1e-4: axisok=False; break
        vals[a].add(round(float(sd["tri"][0][a]),4))
    if not axisok: continue
    if not all(len(v)==2 for v in vals):
        continue
    okn+=1
    lo=[min(v) for v in vals]; hi=[max(v) for v in vals]
    rec=np.array(lo+hi)
    bb=np.array(M.bbox_of_sides(sides))
    d=np.abs(rec-bb).max()
    if d>0.5:
        bad+=1
        if len(worst)<5: worst.append((si, round(float(d),2), np.round(rec,1), np.round(bb,1)))
print("可还原(6面/全轴对齐/每轴2值) %d 个；与 side_bbox 不符 %d 个" % (okn, bad))
for w in worst: print("  ", w)
