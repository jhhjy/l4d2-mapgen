# -*- coding: utf-8 -*-
"""R544 附带：`coord2map/shopfront` 在 D1_01 机位附近的面向清单。

回答的问题：那块"白矩形"是不是 shopfront 的面在斜射下被 $phong 打白。
做法：解析 VMF 所有 face，取材质为 coord2map/shopfront 的，算面中心、到 D1_01 的距离、
方位角 atan2(dy,dx)（度，0=+X，90=+Y）、以及法线是否朝向相机。
用法: python tool/lightprobe/_r544_shopfront_view.py <vmf>
"""
import math
import re
import sys

CAM = (-1037.5, -1862.5, 567.0)   # D1_01 机位
TARGET = b"coord2map/shopfront"
FACE_RE = re.compile(rb'(?m)^[ \t]*side[ \t]*\r?\n[ \t]*\{')


def match_brace(buf, start):
    lvl, i = 0, start
    while i < len(buf):
        c = buf[i:i + 1]
        if c == b"{":
            lvl += 1
        elif c == b"}":
            lvl -= 1
            if lvl == 0:
                return i
        i += 1
    raise RuntimeError("花括号不配对")


def main():
    vmf = sys.argv[1]
    buf = open(vmf, "rb").read()
    print("文件:", vmf)

    faces = []
    pos = 0
    while True:
        m = FACE_RE.search(buf, pos)
        if not m:
            break
        lb = buf.index(b"{", m.start())
        rb = match_brace(buf, lb)
        body = buf[lb:rb + 1]
        if TARGET in body:
            pm = re.search(rb'"plane"\s+"\(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\)"', body)
            if pm:
                v = [float(x) for x in pm.groups()]
                p1 = v[0:3]
                p2 = v[3:6]
                p3 = v[6:9]
                ctr = [(p1[i] + p2[i] + p3[i]) / 3 for i in range(3)]
                # 法线 = (p2-p1) × (p3-p1)
                u = [p2[i] - p1[i] for i in range(3)]
                w = [p3[i] - p1[i] for i in range(3)]
                n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]]
                ln = math.sqrt(sum(c * c for c in n)) or 1.0
                n = [c / ln for c in n]
                d = math.dist(ctr, CAM)
                tocam = [CAM[i] - ctr[i] for i in range(3)]
                lt = math.sqrt(sum(c * c for c in tocam)) or 1.0
                dot = sum(n[i] * tocam[i] / lt for i in range(3))
                az = math.degrees(math.atan2(ctr[1] - CAM[1], ctr[0] - CAM[0]))
                faces.append((d, az, dot, ctr, n))
        pos = rb + 1

    print("shopfront 面数: %d" % len(faces))
    near = [f for f in faces if f[0] < 2500 and f[2] > 0]  # 2500u 内且法线朝相机
    print("2500u 内且法线朝向相机: %d 面" % len(near))
    near.sort(key=lambda x: x[0])
    print("\n  距离u   方位角°   朝相机   中心(x,y,z)")
    for d, az, dot, ctr, _n in near[:20]:
        print("  %7.0f  %8.1f  %6.2f   (%8.0f,%8.0f,%7.0f)" % (d, az, dot, ctr[0], ctr[1], ctr[2]))
    if not near:
        print("  （无：这个机位附近没有朝相机的 shopfront 面）")

    # 顺带：把 2500u 内所有 shopfront 面（不论朝向）也列一下，便于判"是否在视锥内"
    allnr = sorted([f for f in faces if f[0] < 2500], key=lambda x: x[0])
    print("\n（参考）2500u 内 shopfront 面共 %d 个，最近 10 个：" % len(allnr))
    for d, az, dot, ctr, _n in allnr[:10]:
        print("  %7.0f  %8.1f  %6.2f   (%8.0f,%8.0f,%7.0f)" % (d, az, dot, ctr[0], ctr[1], ctr[2]))


if __name__ == "__main__":
    main()