import json, sys, numpy as np
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import make_r552_facade as M
txt=open(M.BASE,"rb").read().decode("latin-1")
spans=M.solid_spans(txt)
B=[]
for s,e in spans:
    sides=M.parse_sides(txt[s:e])
    if len(sides)<4: continue
    B.append(M.bbox_of_sides(sides))
B=np.array(B,float)
cams=np.array([[c["origin"][0],c["origin"][1],c["origin"][2]] for c in json.load(open(M.SHOTPLAN,encoding="utf-8-sig"))["cameras"]],float)
P=cams[8]; T=np.array([-3800.0,-1388.0,500.0])
D=(T-P); dist=np.linalg.norm(D)
h=M.rays_hit_many(B, P[None,:], D[None,:])[0]
print("dist %.1f  hit %.3f" % (dist, h))
lo,hi=B[:,0::2],B[:,1::2]
inv=1.0/np.where(np.abs(D)<1e-12,1e-12,D)
t0=(lo-P)*inv; t1=(hi-P)*inv
tmin=np.minimum(t0,t1).max(axis=1); tmax=np.maximum(t0,t1).min(axis=1)
ok=(tmax>=np.maximum(tmin,0))&(tmin>1e-6)
o=np.argsort(np.where(ok,tmin,np.inf))[:5]
for i in o: print("  t=%.4f box=%s" % (tmin[i], np.round(B[i],1)))
