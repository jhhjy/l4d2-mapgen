# -*- coding: utf-8 -*-
"""直接从 png 重算整批指标（不信任目录里历史 all250.json，避免混入旧批次）。
口径与 eval216.py 完全一致：
    mean      = 3 通道均值
    p_any250  = 三通道同时 >=250 的像素占比（历史命名沿用 p_any250）
用法: python score_all.py <根目录> [目录名通配，默认 pin25_216*]
"""
import glob
import json
import os
import sys

import numpy as np
from PIL import Image

MEAN_MIN = 40.0
OVER_MAX = 25.0
GROUP_LO, GROUP_HI = 100.0, 160.0


def main():
    root = sys.argv[1]
    pat = sys.argv[2] if len(sys.argv) > 2 else 'pin25_216*'
    files = []
    for d in sorted(glob.glob(os.path.join(root, pat))):
        files.extend(sorted(glob.glob(os.path.join(d, '*.png'))))
    if not files:
        # 兼容 b1/b2/... 分批子目录：目录本身没有 png 就往下递归一层
        for d in sorted(glob.glob(os.path.join(root, pat))):
            files.extend(sorted(glob.glob(os.path.join(d, '**', '*.png'), recursive=True)))
    if not files:
        print('没有 png')
        return 1

    rows = []
    for f in files:
        a = np.asarray(Image.open(f).convert('RGB')).astype(np.float32)
        name = os.path.basename(f)
        parts = name.split('_')
        block = parts[2] if len(parts) > 2 else '?'
        seq = parts[3] if len(parts) > 3 else '?'
        rows.append({
            'file': name,
            'cam': '%s_%s' % (block, seq),
            'dir': parts[-1].replace('.png', ''),
            'mean': round(float(a.mean()), 2),
            'p_any250': round(float(np.all(a >= 250, axis=2).mean() * 100), 2),
        })

    ms = np.array([r['mean'] for r in rows], dtype=np.float64)
    dark = [r for r in rows if r['mean'] < MEAN_MIN]
    over = [r for r in rows if r['p_any250'] > OVER_MAX]
    print('帧数 %d' % len(rows))
    print('整体 mean %.2f  中位 %.2f  最小 %.2f  最大 %.2f' % (
        ms.mean(), np.median(ms), ms.min(), ms.max()))
    print('单张 mean>=40 不过 %d 张；单张 any250<=25%% 不过 %d 张' % (len(dark), len(over)))
    print('整组 mean 落在 [100,160]：%s' % ('PASS' if GROUP_LO <= ms.mean() <= GROUP_HI else 'FAIL'))
    print()
    for r in sorted(dark, key=lambda x: x['mean']):
        print('  暗 %-58s mean=%6.2f any250=%5.2f%%' % (r['file'], r['mean'], r['p_any250']))
    for r in sorted(over, key=lambda x: -x['p_any250']):
        print('  过 %-58s mean=%6.2f any250=%5.2f%%' % (r['file'], r['mean'], r['p_any250']))
    print()

    by_cam = {}
    for r in rows:
        by_cam.setdefault(r['cam'], []).append(r)
    stat = sorted((float(np.mean([x['mean'] for x in rs])), cam, len(rs),
                   min(x['mean'] for x in rs))
                  for cam, rs in by_cam.items())
    print('--- 最暗 12 机位 ---')
    for m, cam, n, mn in stat[:12]:
        print('  %-9s 向 %2d  均 %6.2f  最暗 %6.2f' % (cam, n, m, mn))
    print('--- 最亮 6 机位 ---')
    for m, cam, n, mn in stat[-6:]:
        print('  %-9s 向 %2d  均 %6.2f  最暗 %6.2f' % (cam, n, m, mn))

    with open(os.path.join(root, 'score_%s.json' % pat.replace('*', 'all')), 'w',
              encoding='utf-8') as fh:
        json.dump({'rows': rows}, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == '__main__':
    sys.exit(main())