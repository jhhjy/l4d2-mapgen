# -*- coding: utf-8 -*-
"""
R561：把五个批次目录（b1..b5）合并成一份 216 张的统一判读。
口径与 eval216.py 完全一致（同一段算式），只是把目录换成多目录，并额外给出：
  - 全量整体 mean / 中位 / 最小 / 最大
  - 单张破线清单（mean<40 或 p_any250>25%）
  - 最暗 15 张 / 最亮 15 张（便于看"还差什么"）

用法
----
python eval216_merge.py <b1目录> <b2目录> ... [输出JSON]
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


def scan(d):
    rows = []
    for f in sorted(glob.glob(os.path.join(d, '*.png'))):
        a = np.asarray(Image.open(f).convert('RGB')).astype(np.float32)
        name = os.path.basename(f)
        parts = name.split('_')
        block = parts[2] if len(parts) > 2 else '?'
        seq = parts[3] if len(parts) > 3 else '?'
        cdir = parts[-1].replace('.png', '') if parts else '?'
        rows.append({
            'file': name,
            'batch': os.path.basename(d),
            'cam': '%s_%s' % (block, seq),
            'dir': cdir,
            'mean': round(float(a.mean()), 2),
            'p_any250': round(float(np.all(a >= 250, axis=2).mean() * 100), 2),
        })
    return rows


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    dirs = [d for d in sys.argv[1:] if os.path.isdir(d)]
    out = None
    if sys.argv[-1].lower().endswith('.json'):
        out = sys.argv[-1]
        dirs = [d for d in dirs if d != out]
    rows = []
    for d in dirs:
        r = scan(d)
        print('  %-14s %3d 张' % (os.path.basename(d), len(r)))
        rows += r

    ms = np.array([r['mean'] for r in rows])
    print('\n总张数 %d' % len(rows))
    print('整体 mean %.2f   中位 %.2f   最小 %.2f   最大 %.2f' %
          (ms.mean(), np.median(ms), ms.min(), ms.max()))
    print('整组均值判据 [%.0f, %.0f]：%s' % (GROUP_LO, GROUP_HI,
          'PASS' if GROUP_LO <= ms.mean() <= GROUP_HI else 'FAIL'))

    dark = [r for r in rows if r['mean'] < MEAN_MIN]
    over = [r for r in rows if r['p_any250'] > OVER_MAX]
    print('单张 mean >= %.0f：%d 张不过' % (MEAN_MIN, len(dark)))
    print('单张 p_any250 <= %.0f%%：%d 张不过' % (OVER_MAX, len(over)))

    if dark:
        print('\n--- 暗破线（按 mean 升序）---')
        for r in sorted(dark, key=lambda t: t['mean']):
            print('  %-58s mean=%6.2f any250=%5.2f%%  [%s]' % (r['file'], r['mean'], r['p_any250'], r['batch']))
    if over:
        print('\n--- 过曝破线 ---')
        for r in sorted(over, key=lambda t: -t['p_any250']):
            print('  %-58s mean=%6.2f any250=%5.2f%%  [%s]' % (r['file'], r['mean'], r['p_any250'], r['batch']))

    print('\n--- 最暗 12 张（存活但偏低）---')
    for r in sorted(rows, key=lambda t: t['mean'])[:12]:
        print('  %-58s mean=%6.2f' % (r['file'], r['mean']))

    by_cam = {}
    for r in rows:
        by_cam.setdefault(r['cam'], []).append(r)
    print('\n--- 按机位（均/最差过曝）---')
    for cam, rs in sorted(by_cam.items()):
        m = sum(x['mean'] for x in rs) / len(rs)
        p = max(x['p_any250'] for x in rs)
        flag = 'OK' if all(x['mean'] >= MEAN_MIN and x['p_any250'] <= OVER_MAX for x in rs) else 'FAIL'
        print('  %-8s 向数 %d  均 %6.2f  最差过曝 %5.2f%%  %s' % (cam, len(rs), m, p, flag))

    if out:
        payload = {
            'dirs': dirs, 'count': len(rows),
            'mean': round(float(ms.mean()), 2), 'median': round(float(np.median(ms)), 2),
            'min': round(float(ms.min()), 2), 'max': round(float(ms.max()), 2),
            'group_pass': bool(GROUP_LO <= ms.mean() <= GROUP_HI),
            'dark_fail': [r['file'] for r in dark], 'over_fail': [r['file'] for r in over],
            'rows': rows,
        }
        with open(out, 'w', encoding='utf-8') as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=1)
        print('\n已写入 %s' % out)
    return 0


if __name__ == '__main__':
    sys.exit(main())