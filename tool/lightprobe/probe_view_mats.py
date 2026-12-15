# -*- coding: utf-8 -*-
"""
R560：按机位做射线扫描，统计"画面里看到的是什么材质"。

为什么需要
----------
7 张玻璃黑帧，换了材质（`glass/urban_glass_03` → `coord2map/window_glass`，240 面）
之后**画面一位没变**（D2_08_b 8.7 → 8.7，D3_05_r 10.8 → 10.8）。
说明那几面黑墙根本不是被换掉的那 240 个面。
灯打上去也只有 +5~+9 的整帧均匀抬升，同样说明不是这些面。

所以必须直接回答："这个机位往这个方向看，命中的是什么材质、各占多少像素比例。"
射线打进 VMF（世界 brush），命中面按材质聚合计数。

用法
----
python probe_view_mats.py <vmf> --cam 1812.5,75,502 --yaw 135 --pitch 4 [--gw 120] [--gh 68] [--fov 75]
"""
import collections
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r'D:\L4D2_Work\repo\tool\lightprobe')

import numpy as np
import raycast_fast as rf
from brush_faces import parse_faces


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    vmf = sys.argv[1]

    def arg(name, default):
        return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default

    cam = [float(x) for x in arg('--cam', '0,0,0').split(',')]
    yaw = float(arg('--yaw', '0'))
    pitch = float(arg('--pitch', '0'))
    gw = int(arg('--gw', '120'))
    gh = int(arg('--gh', '68'))
    fov = float(arg('--fov', '75'))

    brushes = parse_faces(vmf)
    mats = []
    for b in brushes:
        mats.append([f.get('mat', '?') for f in b['faces']])

    BR, cells, cell, bbox, _ = rf.load(vmf)
    print('brush %d，机位 (%.1f,%.1f,%.1f) yaw=%.1f pitch=%.1f fov=%.0f 网格 %dx%d'
          % (len(brushes), cam[0], cam[1], cam[2], yaw, pitch, fov, gw, gh))

    # 相机基向量（Source：yaw 绕 z，pitch 抬头为正）
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    fwd = np.array([cy * cp, sy * cp, -sp])
    right = np.array([sy, -cy, 0.0])
    up = np.cross(right, fwd)

    th = math.tan(math.radians(fov) / 2)
    tv = th * gh / gw
    tally = collections.Counter()
    hits = 0
    for j in range(gh):
        for i in range(gw):
            u = (2 * (i + 0.5) / gw - 1) * th
            v = (1 - 2 * (j + 0.5) / gh) * tv
            d = fwd + right * u + up * v
            d = d / np.linalg.norm(d)
            r = rf.cast(BR, cells, cell, cam, d)
            if r is None:
                tally['<打空/天空>'] += 1
                continue
            t, bi, fi = r
            hits += 1
            tally[mats[bi][fi]] += 1

    total = gw * gh
    print('命中 %d / %d' % (hits, total))
    for k, v in tally.most_common(14):
        print('  %-44s %6d  %5.1f%%' % (k[:44], v, v * 100.0 / total))
    return 0


if __name__ == '__main__':
    sys.exit(main())
