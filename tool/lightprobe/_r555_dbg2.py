# -*- coding: utf-8 -*-
"""调试 brush0：手工把 5 个平面翻成外法线，看 _polygon 的各阶段计数。"""
import sys
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import numpy as np, brush_faces as BF
sides=[
 (np.array([0.,0,-1.]),-296.03),
 (np.array([0.,0,1.]),136.03),
 (np.array([-0.,1.,0.]),-120.00),
 (np.array([-1.,0,0.]),0.00),
 (np.array([0.063,-0.998,0.]),-119.76),
]
tris=[[[-3779.5,-120,296.0],[0.,120,296.0],[0.,-120,296.0]],
      [[-3779.5,-120,136.0],[0.,-120,136.0],[0.,120,136.0]],
      [[-3779.5,-120,296.0],[0.,-120,296.0],[0.,-120,136.0]],
      [[0.,-120,296.0],[0.,120,296.0],[0.,120,136.0]],
      [[0.,120,296.0],[-3779.5,-120,296.0],[-3779.5,-120,136.0]]]
# 投票结果
for k,(n,d) in enumerate(sides):
    others=[np.array(q) for j in range(5) if j!=k for q in tris[j]]
    marg=[float(n@q-d) for q in others]
    print("side%d median_margin=%.2f -> flip=%s"%(k,np.median(marg), np.median(marg)>0))
# 全部翻成外法线后看内部点是否满足 n·x<=d
P=[]
for k,(n,d) in enumerate(sides):
    others=[np.array(q) for j in range(5) if j!=k for q in tris[j]]
    f=1.0 if np.median([float(n@q-d) for q in others])<=0 else -1.0
    P.append(np.array([*(n*f), d*f]))
P=np.array(P)
c=np.array([-1800.,0,216.])   # 内部点估计
print("内部点 margins:", np.round(P[:,:3]@c-P[:,3],1))
for k in range(5):
    Q=P.copy(); Q[[0,k]]=Q[[k,0]]
    pts=BF._polygon(Q,0)
    print("面%d -> 顶点 %s"%(k, "None" if pts is None else len(pts)))
