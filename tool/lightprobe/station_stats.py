# -*- coding: utf-8 -*-
"""按"机位坐标"汇总 216 全量，列出整台均值 <100 的机位，作为补灯选址依据。

为什么要重写
------------
eval216/score_all 的 cam 字段是「区块_方向」，把同区块 6~9 台机位混在一起，
看不出"哪个点暗"。这里按文件名里的坐标聚合成"台"，才是补灯该看的单位。

用法: python station_stats.py <pin25 多批目录根> [阈值，默认100]
"""
import glob
import json
import os
import sys

import numpy as np


def rows_of(d):
    j = os.path.join(d, 'all250.json')
    if not os.path.isfile(j):
        return []
    data = json.load(open(j, encoding='utf-8'))
    return data['rows'] if isinstance(data, dict) else data


def key_of(row):
    parts = row['file'].split('_')
    try:
        return (round(float(parts[-4]), 1), round(float(parts[-3]), 1),
                round(float(parts[-2]), 1))
    except (ValueError, IndexError):
        return None


def main():
    root = sys.argv[1]
    thr = float(sys.argv[2]) if len(sys.argv) > 2 else 100.0

    st = {}
    for d in sorted(glob.glob(os.path.join(root, 'pin25_216_*'))):
        for r in rows_of(d):
            k = key_of(r)
            if not k:
                continue
            st.setdefault(k, []).append(r['mean'])

    out = []
    for k, v in st.items():
        out.append((float(np.mean(v)), k, len(v), min(v)))
    out.sort()

    print('机位总数 %d，阈值 %.0f' % (len(out), thr))
    print()
    print('--- 全部机位（由暗到亮）---')
    for m, k, n, mn in out:
        flag = ' ← 补灯' if m < thr else ''
        print('  (%8.1f,%8.1f,%6.1f)  向 %d  均 %6.2f  最暗 %6.2f%s' % (
            k[0], k[1], k[2], n, m, mn, flag))

    low = [x for x in out if x[0] < thr]
    print()
    print('低于阈值 %d 台' % len(low))
    with open(os.path.join(root, 'stations.json'), 'w', encoding='utf-8') as fh:
        json.dump([{'mean': m, 'origin': list(k), 'n': n, 'min': mn}
                   for m, k, n, mn in out], fh, ensure_ascii=False, indent=1)
    print('已写 stations.json')
    return 0


if __name__ == '__main__':
    sys.exit(main())