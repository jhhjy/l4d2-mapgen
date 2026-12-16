import json, sys, numpy as np
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import make_r552_facade as M
txt=open(M.BASE,"rb").read().decode("latin-1")
spans=M.solid_spans(txt)
boxes=[]
for s,e in spans:
    sides=M.parse_sides(txt[s:e])
    if len(sides)<4: continue
    boxes.append(M.bbox_of_sides(sides))
B=np.array(boxes,float)
print("盒 %d；零体积盒 %d；任一水平边>2000 的盒 %d" % (len(B), int(((B[:,1]-B[:,0])*(B[:,3]-B[:,2])*(B[:,5]-B[:,4])<=0).sum()), int((np.maximum(B[:,1]-B[:,0],B[:,3]-B[:,2])>2000).sum())))
cams=np.array([[c["origin"][0],c["origin"][1],c["origin"][2]] for c in json.load(open(M.SHOTPLAN,encoding="utf-8-sig"))["cameras"]],float)
# 造一条射线：cam_09 -> 某点
P=cams[8]; T=np.array([-3800.0, -1388.0, 500.0])
D=T-P; dist=np.linalg.norm(D)
inv=1.0/np.where(np.abs(D)<1e-12,1e-12,D)
t0=(B[:,0:3]-P)*inv; t1=(B[:,3:6]-P)*inv
tmin=np.minimum(t0,t1).max(axis=1); tmax=np.maximum(t0,t1).min(axis=1)
ok=(tmax>=np.maximum(tmin,0))&(tmin>1e-6)
print("P",P,"dist %.1f"%dist,"候选命中 %d"%ok.sum())
idx=np.where(ok)[0][np.argsort(tmin[ok])[:5]]
for i in idx:
    print("  t=%.1f box=%s" % (tmin[i], np.round(B[i],1)))
print("cam 是否在某个盒里:", int(((B[:,0]<=P[0])&(B[:,1]>=P[0])&(B[:,2]<=P[1])&(B[:,3]>=P[1])&(B[:,4]<=P[2])&(B[:,5]>=P[2])).sum()))
