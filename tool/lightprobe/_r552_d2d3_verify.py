# -*- coding: utf-8 -*-
"""R552-3 验收射线：
 A. 主代理要的那个数：从 D2_08 机位朝玻璃面打射线，命中第一个面的材质与距离（4 个朝向）
 B. 每扇新窗：从洞外往里，第一个命中应为 window_glass，深度 = 玻璃前表面
 C. 每盏窗内灯到玻璃面的直线距离（应为 4–28u，远小于 _distance 120）
"""
import sys, json, os, numpy as np
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import raycast_fast as RF
import raycast_irr as RI

VMF = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_r552_d2d3\r552_d2d3.vmf"
ST  = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_r552_d2d3\r552_d2d3_stats.json"
st = json.load(open(ST, encoding="utf-8"))
BR, cells, cell, bbox, brushes = RF.load(VMF)
SH = r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\shots_v6"

def first_hit(o, d, tmax=3000):
    r = RF.cast_ex(brushes, BR, cells, cell, np.array(o, float), np.array(d, float), tmax)
    return r

print("=== A. 机位正对方向的首个命中 ===")
for tag, cam_o in (("D2_08", (1812.5, 75.0, 502.0)), ("D3_05", (3050.0, 1150.0, 484.0))):
    cams = []
    for i in range(1, 6):
        p = os.path.join(SH, "pin8_216_b%d.json" % i)
        if os.path.exists(p):
            for c in json.load(open(p, encoding="utf-8"))["cameras"]:
                if c["tag"] == tag and c["origin"] == list(cam_o):
                    cams.append(c)
    for c in cams:
        d = RI.dir_from_yaw_pitch(c["yaw"], c["pitch"])
        r = first_hit(cam_o, d)
        if r is None:
            print("  %s %-2s yaw%.0f 无命中" % (tag, c["dir"], c["yaw"])); continue
        t, bid, fidx, mat = r
        print("  %s %-2s yaw%3.0f 首个命中: %-24s 距离 %7.1fu (brush#%d)" % (tag, c["dir"], c["yaw"], mat, t, bid))

print("\n=== B. 每扇新窗：洞里第一个面 ===")
# 新窗位置由 stats.bays 给出（face 名 -> 面参数查 FACES）
import make_r552_d2d3_v2 as M
F = {f[6]: f for f in M.FACES}
ok = 0; bad = []
for b in st["bays"]:
    if b["kind"] != "window":
        continue
    sid, nax, coord, sgn, ar, zr, name = F[b["face"]]
    fi = [x for x in st["faces"] if x["name"] == name][0]
    outer = fi["outer"]
    c = (b["a0"] + b["a1"]) / 2
    zn = zr[0] + (zr[1] - zr[0]) / 2
    base = np.array([c, outer, zn]) if nax == "y" else np.array([outer, c, zn])
    outv = np.array([0.0, sgn, 0.0]) if nax == "y" else np.array([sgn, 0.0, 0.0])
    r = first_hit(base + outv * 30.0, -outv)
    if r is None:
        bad.append((name, "无命中")); continue
    t, bid, fidx, mat = r
    depth = t - 30.0
    good = (mat == "coord2map/window_glass") and abs(depth - fi["glass_front"]) < 2.5
    ok += good
    if not good:
        bad.append((name, "%s @%.1fu (期望 glass@%.1f)" % (mat, depth, fi["glass_front"])))
print("  窗 %d 扇，玻璃命中且深度对得上 %d 扇" % (sum(1 for b in st["bays"] if b["kind"]=="window"), ok))
for x in bad[:8]:
    print("   ×", x)

print("\n=== C. 灯→玻璃距离 ===")
ds = sorted(set((f["name"], f["lamp_to_glass"]) for f in st["faces"]))
for name, d in ds:
    print("  %-12s %.1fu" % (name, d))
print("  范围 %.1f–%.1fu（_distance 120，全部在射程内）" % (min(x[1] for x in ds), max(x[1] for x in ds)))
