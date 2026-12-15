# -*- coding: utf-8 -*-
"""立面覆盖率扫描：删了 58 块旧皮，验证新皮把整面盖满、不漏缝。
对每面在 a×z 上打 24×12 网格射线（从外皮外 30u 朝墙里），首个命中落在
[outer-1, panel_back+1] 区间算"被新皮挡住"，否则算缺口。"""
import sys, json, os
import numpy as np
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import raycast_fast as RF
import make_r552_d2d3_v2 as M
OUT = M.OUT_DIR
VMF = os.path.join(OUT, "r552_d2d3.vmf")
st = json.load(open(os.path.join(OUT, "r552_d2d3_stats.json"), encoding="utf-8"))
BR, cells, cell, bbox, brushes = RF.load(VMF)
FI = {x["name"]: x for x in st["faces"]}
F = {f[6]: f for f in M.FACES}
tot = 0; holes = 0; worst = []
for name, fi in FI.items():
    sid, nax, coord, sgn, ar, zr, _ = F[name]
    outer = fi["outer"]; back = fi["panel_back"]
    inside = abs(outer - back)
    na, nz = 24, 12
    h = 0
    for ia in range(na):
        a = ar[0] + (ar[1] - ar[0]) * (ia + 0.5) / na
        for iz in range(nz):
            z = zr[0] + (zr[1] - zr[0]) * (iz + 0.5) / nz
            o = np.array([a, outer, z]) if nax == "y" else np.array([outer, a, z])
            d = np.array([0.0, -sgn, 0.0]) if nax == "y" else np.array([-sgn, 0.0, 0.0])
            o = o + (np.array([0.0, sgn, 0.0]) if nax == "y" else np.array([sgn, 0.0, 0.0])) * 30.0
            r = RF.cast_ex(brushes, BR, cells, cell, o, d, 200.0)
            tot += 1
            if r is None:
                h += 1; continue
            t, bid, fidx, mat = r
            dep = t - 30.0                       # 距外皮平面的深度
            if dep > inside + 3.0:               # 穿到皮背面之后 = 漏缝
                h += 1
    holes += h
    if h:
        worst.append((name, h))
        print("  %-12s 缺口 %d/%d" % (name, h, na * nz))
print("总射线 %d，缺口 %d，覆盖率 %.4f" % (tot, holes, 1 - holes / tot))
json.dump({"rays": tot, "holes": holes, "cover": round(1 - holes / tot, 5),
           "by_face": worst}, open(os.path.join(OUT, "cover.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
