import json, numpy as np, sys
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import verify_r552_facade as V
txt = open(V.VMF,"rb").read().decode("latin-1")
B = V.boxes_from_vmf(txt)
sc = json.load(open(V.SIDE, encoding="utf-8"))
ops = sc["openings"]
base = open(r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin43\golden_medium_wall_pin43.vmf","rb").read().decode("latin-1")
BB = V.boxes_from_vmf(base)
bs = set(tuple(np.round(b,3)) for b in BB)
for i in (136, 332):
    o = ops[i]
    cx,cy,cz = o["center"]; ax=o["axis"]; sgn=o["outward"]
    lat = np.array([0,1.0,0]) if ax=="x" else np.array([1.0,0,0])
    P = np.array([cx,cy,cz])
    for s in (+1,-1):
        d = V.ray_hit(B, P, lat*s)
        hit = P + lat*s*d
        # 找出穿过命中点的刷子
        cand = [b for b in B if all(b[k]-0.01 <= hit[k] <= b[k+3]+0.01 for k in range(3))]
        print("op %d %s sgn%+d 侧向命中 %.3f 击点 %s" % (i, ax, s, d, np.round(hit,2)))
        for b in cand[:4]:
            key = tuple(np.round(b,3))
            print("    box", np.round(b,2), "在基版里:", key in bs)
    print("  opening:", json.dumps(o, ensure_ascii=False))
