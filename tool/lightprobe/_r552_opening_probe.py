# -*- coding: utf-8 -*-
"""验证真开口：从街面向墙里打射线，穿过洞口后应命中 window_glass（深度≈36u），
而不是在 0u 就撞到 brick 贴图面。同时验证窗内光灯位置在洞口内 8u。"""
import sys, json, numpy as np
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import raycast_fast as RF

VMF = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_r552_sample\r552_sample_demo.vmf"
ST  = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_r552_sample\r552_sample_stats.json"
st = json.load(open(ST, encoding="utf-8"))["demo"]
BR, cells, cell, bbox, brushes = RF.load(VMF)

# 三个样本面的街面参数（与生成器一致）
FACES = [dict(nax="y", out_v=1467.59, ddir=+1, aax="x"),
         dict(nax="y", out_v=1467.59, ddir=+1, aax="x"),
         dict(nax="x", out_v=-3677.63, ddir=-1, aax="y")]
wins = [(b["panel"], (b["a0"] + b["a1"]) / 2) for b in st["bays"] if b["kind"] == "window"]
print("窗开间:", wins)
z = 239.0 + 96 + 64          # 洞口中心
for panel, c in wins:
    F = FACES[panel]
    d = np.array([0, F["ddir"], 0], float) if F["nax"] == "y" else np.array([F["ddir"], 0, 0], float)
    o = np.array([c, F["out_v"], z], float) if F["nax"] == "y" else np.array([F["out_v"], c, z], float)
    o = o - d * 300.0        # 从街面上方 300u 处出发
    hits = []
    cur = o.copy()
    for k in range(6):
        r = RF.cast(BR, cells, cell, cur, d, 600.0)
        if r is None:
            hits.append(("无命中", None, None)); break
        t, bid, fidx = r
        p = cur + d * t
        hits.append((round(float(np.linalg.norm(p - o)), 1), brushes[bid]["faces"][fidx]["mat"], bid))
        cur = p + d * 0.6
    print("panel%d 洞口中心 y=%.1f 射线:" % (panel, c))
    for h in hits:
        print("    深度 %s  材质 %s  brush %s" % h)
