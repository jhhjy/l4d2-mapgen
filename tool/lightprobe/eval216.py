# -*- coding: utf-8 -*-
"""
R560：216 张实拍的统一判读（一次算完，输出 CSV/JSON/控制台三份）。

为什么要写
----------
引擎脚本每站打印的「亮度/过曝」是快速估计，实测和 all250 口径差 5 倍
（`D1_01前` 报 129.7/11%，实际 125.8/2.07%）。所以判读一律走这里。

判据（与 repo/reports/r517_criteria.json 的「光照判据.画面亮度」一致）
    单张 mean        >= 40
    单张 p_any250    <= 25%
    整组 mean        落在 [100, 160]

用法
----
python eval216.py <截图目录> [输出JSON路径]
文件名约定：<前缀>_shot_<区块>_<方向>_<x>_<y>_<z>_<中文方向>.png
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
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    d = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(d, 'eval216.json')

    files = sorted(glob.glob(os.path.join(d, '*.png')))
    if not files:
        print('目录里没有 png：%s' % d)
        return 1

    rows = []
    for f in files:
        a = np.asarray(Image.open(f).convert('RGB')).astype(np.float32)
        name = os.path.basename(f)
        parts = name.split('_')
        # <前缀>_shot_<区块>_<方向>_<x>_<y>_<z>_<中文方向>
        block = parts[2] if len(parts) > 2 else '?'
        seq = parts[3] if len(parts) > 3 else '?'
        cdir = parts[-1].replace('.png', '') if parts else '?'
        rows.append({
            'file': name,
            'cam': '%s_%s' % (block, seq),
            'dir': cdir,
            'mean': round(float(a.mean()), 2),
            'p_any250': round(float(np.all(a >= 250, axis=2).mean() * 100), 2),
        })

    ms = np.array([r['mean'] for r in rows])
    ps = np.array([r['p_any250'] for r in rows])

    bad_dark = [r for r in rows if r['mean'] < MEAN_MIN]
    bad_over = [r for r in rows if r['p_any250'] > OVER_MAX]

    print('张数 %d' % len(rows))
    print('整体 mean %.2f   中位 %.2f   最小 %.2f   最大 %.2f' %
          (ms.mean(), np.median(ms), ms.min(), ms.max()))
    print('整组均值判据 [%.0f, %.0f]：%s' % (GROUP_LO, GROUP_HI,
          'PASS' if GROUP_LO <= ms.mean() <= GROUP_HI else 'FAIL'))
    print('单张 mean >= %.0f：%d 张不过' % (MEAN_MIN, len(bad_dark)))
    print('单张 p_any250 <= %.0f%%：%d 张不过' % (OVER_MAX, len(bad_over)))
    print()

    if bad_dark:
        print('--- 暗破线 ---')
        for r in sorted(bad_dark, key=lambda t: t['mean']):
            print('  %-58s mean=%6.2f  any250=%5.2f%%' % (r['file'], r['mean'], r['p_any250']))
        print()

    if bad_over:
        print('--- 过曝破线 ---')
        for r in sorted(bad_over, key=lambda t: -t['p_any250']):
            print('  %-58s mean=%6.2f  any250=%5.2f%%' % (r['file'], r['mean'], r['p_any250']))
        print()

    # 按机位汇总（同一台六向）
    by_cam = {}
    for r in rows:
        by_cam.setdefault(r['cam'], []).append(r)
    print('--- 按机位 ---')
    for cam, rs in sorted(by_cam.items()):
        m = sum(x['mean'] for x in rs) / len(rs)
        p = max(x['p_any250'] for x in rs)
        flag = 'OK' if all(x['mean'] >= MEAN_MIN and x['p_any250'] <= OVER_MAX for x in rs) else 'FAIL'
        print('  %-8s 向数 %d  均 %6.2f  最差过曝 %5.2f%%  %s' % (cam, len(rs), m, p, flag))

    payload = {
        'dir': d,
        'count': len(rows),
        'mean': round(float(ms.mean()), 2),
        'median': round(float(np.median(ms)), 2),
        'min': round(float(ms.min()), 2),
        'max': round(float(ms.max()), 2),
        'group_pass': bool(GROUP_LO <= ms.mean() <= GROUP_HI),
        'dark_fail': [r['file'] for r in bad_dark],
        'over_fail': [r['file'] for r in bad_over],
        'rows': rows,
    }
    with open(out, 'w', encoding='utf-8') as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1)
    print()
    print('已写入 %s' % out)
    return 0


if __name__ == '__main__':
    sys.exit(main())