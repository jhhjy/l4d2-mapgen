# -*- coding: utf-8 -*-
"""按 tgts 的真实顺序探测每个窗洞是否真开口。
tgts 顺序 = 文件里 solid 出现顺序（877 在 882/883 之前），所以不能按 panel 下标猜朝向，
必须在生成器里把 face 名写进 stats —— 这里直接按 bbox 反推。"""
import sys, json, numpy as np
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import raycast_fast as RF
import make_r552_sample as M

VMF = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_r552_sample\r552_sample_demo.vmf"
ST  = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_r552_sample\r552_sample_stats.json"
st = json.load(open(ST, encoding="utf-8"))["demo"]
BR, cells, cell, bbox, brushes = RF.load(VMF)

# 复算 tgts 顺序（与生成器同一套定位逻辑）
txt = open(VMF, "rb").read().decode("utf-8", "replace")
spans = M.solid_spans(txt)
order = []
for (s, e) in spans:
    sides = M.parse_sides(txt[s:e])
    if len(sides) != 6:
        continue
    bb = M.bbox_of_sides(sides)
    for t in M.TARGETS:
        if all(abs(bb[k] - t["bbox"][k]) < 1.0 for k in range(6)):
            order.append((t["nax"], t["out_v"], t["ddir"], t["aax"], bb))
            break
print("tgts 顺序:", [(o[0], o[1]) for o in order])

z_win = 239.0 + 96 + 64
for b in st["bays"]:
    ti = b["panel"]
    nax, out_v, ddir, aax, bb = order[ti]
    c = (b["a0"] + b["a1"]) / 2
    d = np.array([0, ddir, 0.0]) if nax == "y" else np.array([ddir, 0.0, 0])
    o = (np.array([c, out_v, z_win]) if nax == "y" else np.array([out_v, c, z_win])) - d * 60.0
    hits, cur = [], o.copy()
    for k in range(6):
        r = RF.cast(BR, cells, cell, cur, d, 400.0)
        if r is None:
            break
        t, bid, fidx = r
        p = cur + d * t
        hits.append((round(float(np.linalg.norm(p - o)), 1), brushes[bid]["faces"][fidx]["mat"]))
        cur = p + d * 0.6
    print("panel%d(%s=%.2f) 开间%s 类型%-7s 洞口中心 %.1f：" % (ti, nax, out_v, b["bay"], b["kind"], c))
    for h in hits:
        print("      深度 %-7s 材质 %s" % h)
