# -*- coding: utf-8 -*-
"""把多批 all250.json 合并成整批统计，列出最暗/最亮的机位与单帧。
用法: python merge216.py <shots_v6 根目录>
只读，不写重型文件。
"""
import json
import os
import sys

import numpy as np


def main():
    root = sys.argv[1]
    rows = []
    for name in sorted(os.listdir(root)):
        p = os.path.join(root, name, 'all250.json')
        if not os.path.isfile(p):
            continue
        with open(p, 'r', encoding='utf-8') as fh:
            data = json.load(fh)
        # 兼容两种写法：早期脚本写的是裸列表，新版写 {rows: [...]}
        if isinstance(data, list):
            data = {'rows': data}
        for r in data['rows']:
            r['batch'] = name
            rows.append(r)

    ms = np.array([r['mean'] for r in rows], dtype=np.float64)
    print('总帧数 %d' % len(rows))
    print('整体 mean %.2f  中位 %.2f  最小 %.2f  最大 %.2f' % (
        ms.mean(), np.median(ms), ms.min(), ms.max()))
    print('mean<40 共 %d 张；p_any250>25%% 共 %d 张' % (
        sum(1 for r in rows if r['mean'] < 40.0),
        sum(1 for r in rows if r['p_any250'] > 25.0)))
    print()

    # 按机位（cam 字段是 D1/D2... 编号，方向在 dir 里）
    by_cam = {}
    for r in rows:
        by_cam.setdefault(r['cam'], []).append(r)
    stat = []
    for cam, rs in by_cam.items():
        m = float(np.mean([x['mean'] for x in rs]))
        stat.append((m, cam, len(rs), min(x['mean'] for x in rs)))
    stat.sort()
    print('--- 最暗 12 个机位 ---')
    for m, cam, n, mn in stat[:12]:
        print('  %-8s 向数 %2d  均 %6.2f  最暗 %6.2f' % (cam, n, m, mn))
    print()
    print('--- 最亮 6 个机位 ---')
    for m, cam, n, mn in stat[-6:]:
        print('  %-8s 向数 %2d  均 %6.2f  最暗 %6.2f' % (cam, n, m, mn))
    print()

    print('--- 最暗 12 单帧 ---')
    for r in sorted(rows, key=lambda x: x['mean'])[:12]:
        print('  %-56s mean=%6.2f any250=%5.2f%%' % (
            r['file'], r['mean'], r['p_any250']))
    return 0


if __name__ == '__main__':
    sys.exit(main())