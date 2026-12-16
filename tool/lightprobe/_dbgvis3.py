import json, sys, numpy as np
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import make_r552_facade as M
txt=open(M.BASE,"rb").read().decode("latin-1")
B=[]
for s,e in M.solid_spans(txt):
    sides=M.parse_sides(txt[s:e])
    if len(sides)<4: continue
    B.append(M.bbox_of_sides(sides))
B=np.array(B,float)
vol=(B[:,1]-B[:,0])*(B[:,3]-B[:,2])*(B[:,5]-B[:,4])
# 造 400 条"机位->随机立面点"的射线做统计
rng=np.random.default_rng(7)
cams=np.array([[c["origin"][0],c["origin"][1],c["origin"][2]] for c in json.load(open(M.SHOTPLAN,encoding="utf-8-sig"))["cameras"]],float)
idx=rng.choice(len(B),400,replace=False)
T=(B[idx][:,0::2]+B[idx][:,1::2])/2.0          # 盒子中心当目标
P=cams[rng.integers(0,36,400)]
D=T-P; dist=np.linalg.norm(D,axis=1); D=D/np.maximum(dist,1e-9)[:,None]
for tag,mask in (("全部盒",np.ones(len(B),bool)),
                 ("体积>5e5",vol>5e5),
                 ("体积>5e5 且 水平边<2000",(vol>5e5)&(np.maximum(B[:,1]-B[:,0],B[:,3]-B[:,2])<2000))):
    h=M.rays_hit_many(B[mask],P,D)
    vis=(h>=dist-2)
    print("%-26s 盒 %5d ；可见比例 %.3f" % (tag, int(mask.sum()), vis.mean()))
