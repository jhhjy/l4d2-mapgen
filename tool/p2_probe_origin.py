# -*- coding: utf-8 -*-
# P2第1步排查：两个 info_changelevel 落点 XY 是否落在任一 nav 区矩形内。
# 引擎 IsOverlapping(Extent) 只判 2D XY（nav_area.cpp:1952），不判 Z。
# 报告：严格命中区、以及按 XY 中心距离最近的若干区（含各自 z 范围）。
import sys, math
sys.path.insert(0, __file__.rsplit("\\", 1)[0])
import nav_parser

NAV = r"D:\L4D2_Work\_r517\rp5_takeover\r517_rp5_first_takeover.nav"
ORIGINS = [("start", 2325.17, -538.71, 1280.0),
           ("rescue", -2578.75, -564.14, 1280.0)]

nav = nav_parser.parse_nav(NAV)
areas = nav["areas"]

def xy_hit(a, x, y):
    # 与引擎 IsOverlapping(Extent) 同口径：lo.x < se.x 且 hi.x > nw.x（点即 lo==hi）
    return (x < a["se"][0] and x > a["nw"][0] and
            y < a["se"][1] and y > a["nw"][1])

for tag, ox, oy, oz in ORIGINS:
    print("=== %s origin=(%.2f, %.2f, %.2f) ===" % (tag, ox, oy, oz))
    hits = [a for a in areas if xy_hit(a, ox, oy)]
    print("严格XY命中区数=%d" % len(hits))
    for a in hits[:8]:
        print("  HIT id=%d nw=%s se=%s center_z=%.1f" %
              (a["id"], [round(v,1) for v in a["nw"]], [round(v,1) for v in a["se"]], a["center"][2]))
    # 最近 8 个区（XY 中心距离）
    ranked = sorted(areas, key=lambda a: math.hypot(a["center"][0]-ox, a["center"][1]-oy))
    print("最近区（XY中心距离 / z）：")
    for a in ranked[:8]:
        d = math.hypot(a["center"][0]-ox, a["center"][1]-oy)
        print("  id=%d d=%.1f nw=(%.1f,%.1f) se=(%.1f,%.1f) cz=%.1f" %
              (a["id"], d, a["nw"][0], a["nw"][1], a["se"][0], a["se"][1], a["center"][2]))
