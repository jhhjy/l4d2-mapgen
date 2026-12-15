# -*- coding: utf-8 -*-
"""顶点计数对照：pin37 vs pin39（只比 side 里的三点定义，逐值比对坐标集合是否完全一致）"""
import re

def verts(path):
    t = open(path, "rb").read().decode("latin-1")
    # 每个 side 的 plane 段是 "(a)(b)(c)" 三连点
    pts = re.findall(r'\(\s*(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)\s*\)\s*\(\s*(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)\s*\)\s*\(\s*(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)\s*\)', t)
    flat = []
    for p in pts:
        flat.extend(p)
    return len(pts), flat

n37, f37 = verts(r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin37\golden_medium_wall_pin37.vmf")
n39, f39 = verts(r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin39\golden_medium_wall_pin39.vmf")
print("plane 三点组数：pin37 %d / pin39 %d" % (n37, n39))
print("坐标字串个数：pin37 %d / pin39 %d" % (len(f37), len(f39)))
print("逐个坐标值完全一致：%s" % (f37 == f39))
