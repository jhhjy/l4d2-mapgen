# -*- coding: utf-8 -*-
"""定位 D2_08 / D3_05 两个机位正对的立面：机位信息 -> 中心射线命中 -> 命中面材质/所属 brush/尺寸"""
import sys, json, os, numpy as np
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import raycast_fast as RF
import raycast_irr as RI

SH = r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\shots_v6"
VMF = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin11fix\golden_medium_wall_pin12.vmf"
BR, cells, cell, bbox, brushes = RF.load(VMF)

want = ("D2_08", "D3_05")
cams = []
for i in range(1, 6):
    p = os.path.join(SH, "pin8_216_b%d.json" % i)
    if os.path.exists(p):
        for c in json.load(open(p, encoding="utf-8"))["cameras"]:
            if c["tag"] in want:
                cams.append(c)
print("命中机位 %d 台" % len(cams))
for c in cams:
    o = np.array(c["origin"], float)
    print("\n%s %s origin=%s yaw=%.1f pitch=%.1f" % (c["tag"], c["dir"], c["origin"], c["yaw"], c["pitch"]))
    # 中心 + 四个偏角射线
    for dyaw in (-30, 0, 30):
        d = RI.dir_from_yaw_pitch(c["yaw"] + dyaw, c["pitch"])
        r = RF.cast_ex(brushes, BR, cells, cell, o, d)
        if r is None:
            print("   yaw%+d 无命中" % dyaw); continue
        t, bid, fidx, mat = r
        f = brushes[bid]["faces"][fidx]
        P = np.vstack([q["pts"] for q in brushes[bid]["faces"]])
        ext = (P[:, 0].max() - P[:, 0].min(), P[:, 1].max() - P[:, 1].min(), P[:, 2].max() - P[:, 2].min())
        print("   yaw%+d t=%7.1f brush#%-5d mat=%-24s 面面积=%8.0f 法线=%s brush尺寸=(%.0f,%.0f,%.0f)"
              % (dyaw, t, bid, mat, f["area"], np.round(f["n"], 2), ext[0], ext[1], ext[2]))
