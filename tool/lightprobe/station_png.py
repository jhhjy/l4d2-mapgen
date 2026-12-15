# -*- coding: utf-8 -*-
"""直接从 png 汇总"每台机位"的六向均值（不依赖 all250.json，分批子目录自动递归）。

【为什么写】station_stats.py 要求每个批次目录里有 all250.json，而 pin34/pin37 的 216 是
先拍后判、没有生成过 all250.json。补灯选址要看的是"哪一台暗"，不能靠 score_all 的
"区块_方向"分组（同区块 6~9 台会混在一起）。

文件名格式：<前缀>_shot_<区块>_<序号>_<x>_<y>_<z>_<方向>.png
用法: python station_png.py <目录> [阈值，默认100]
"""
import glob
import os
import sys

import numpy as np
from PIL import Image


def main():
    root = sys.argv[1]
    thr = float(sys.argv[2]) if len(sys.argv) > 2 else 100.0

    files = sorted(glob.glob(os.path.join(root, '**', '*.png'), recursive=True))
    if not files:
        print('没有 png')
        return 1

    st = {}
    for f in files:
        name = os.path.basename(f)
        parts = name.split('_')
        try:
            x, y, z = float(parts[-4]), float(parts[-3]), float(parts[-2])
        except (ValueError, IndexError):
            continue
        a = np.asarray(Image.open(f).convert('RGB')).astype(np.float32)
        key = (round(x, 1), round(y, 1), round(z, 1))
        st.setdefault(key, []).append((round(float(a.mean()), 2), parts[-1].replace('.png', '')))

    rows = []
    for k, v in st.items():
        means = [m for m, _ in v]
        rows.append({'xyz': k, 'n': len(v), 'avg': round(sum(means) / len(means), 2),
                     'min': min(means), 'max': max(means),
                     'per': sorted(v)})
    rows.sort(key=lambda r: r['avg'])

    print('机位 %d 台 / 帧 %d 张 / 阈值 %.0f' % (len(rows), len(files), thr))
    print('')
    print('--- 由暗到亮（前 14 台）---')
    for r in rows[:14]:
        print('  (%8.1f,%8.1f,%7.1f)  均 %6.2f  最暗 %6.2f  最亮 %6.2f  %d 向' % (
            r['xyz'][0], r['xyz'][1], r['xyz'][2], r['avg'], r['min'], r['max'], r['n']))
        print('       ' + '  '.join('%s=%.1f' % (d, m) for m, d in r['per']))
    print('')
    low = [r for r in rows if r['avg'] < thr]
    print('整台均值 <%.0f 的机位 %d 台；全批整组 mean %.2f' % (
        thr, len(low), round(float(np.mean([r['avg'] for r in rows])), 2)))
    return 0


if __name__ == '__main__':
    sys.exit(main())