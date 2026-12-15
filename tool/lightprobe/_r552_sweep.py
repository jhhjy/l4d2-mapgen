# -*- coding: utf-8 -*-
"""遮挡闭环清扫：对每扇新窗打射线，凡"第一个命中不是本窗玻璃"的，把挡在前面那块 solid
的 bbox 写进 force_cut.json，交给生成器整块切掉（下一轮重出）。
这是 R552 的交付前自检，不依赖"皮归集"的匹配规则是否完备。"""
import sys, json, os
import numpy as np
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import raycast_fast as RF
import make_r552_d2d3_v2 as M

OUT = M.OUT_DIR
VMF = os.path.join(OUT, "r552_d2d3.vmf")
ST = os.path.join(OUT, "r552_d2d3_stats.json")
FORCE = os.path.join(OUT, "force_cut.json")
st = json.load(open(ST, encoding="utf-8"))
BR, cells, cell, bbox, brushes = RF.load(VMF)
F = {f[6]: f for f in M.FACES}
FI = {x["name"]: x for x in st["faces"]}

def brush_bbox(b):
    xs = []; ys = []; zs = []
    for f in b["faces"]:
        for k in range(len(f["pts"])):
            p = f["pts"][k]
            xs.append(p[0]); ys.append(p[1]); zs.append(p[2])
    return [min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)]

cuts = []
if os.path.exists(FORCE):
    cuts = json.load(open(FORCE, encoding="utf-8"))["bboxes"]

bad = 0; good = 0
for b in st["bays"]:
    if b["kind"] != "window":
        continue
    sid, nax, coord, sgn, ar, zr, name = F[b["face"]]
    fi = FI[name]
    outer = fi["outer"]
    c = (b["a0"] + b["a1"]) / 2
    zn = zr[0] + (zr[1] - zr[0]) / 2
    base = np.array([c, outer, zn]) if nax == "y" else np.array([outer, c, zn])
    outv = np.array([0.0, sgn, 0.0]) if nax == "y" else np.array([sgn, 0.0, 0.0])
    r = RF.cast_ex(brushes, BR, cells, cell, base + outv * 30.0, -outv, 300.0)
    if r is None:
        bad += 1; print("  %-12s 无命中" % name); continue
    t, bid, fidx, mat = r
    depth = t - 30.0
    if mat == "coord2map/window_glass" and abs(depth - fi["glass_front"]) < 2.5:
        good += 1; continue
    bad += 1
    bb = brush_bbox(brushes[bid])
    print("  %-12s 被 %-24s 挡在 %.1fu  bbox=%s" % (name, mat, depth, [round(v, 2) for v in bb]))
    cuts.append([round(v, 2) for v in bb])

print("窗 %d 扇：干净 %d，被挡 %d" % (good + bad, good, bad))
json.dump({"bboxes": cuts}, open(FORCE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("force_cut.json 现有 %d 条" % len(cuts))
