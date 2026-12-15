# -*- coding: utf-8 -*-
"""门禁用的截图评分器（numpy 精确版，口径与 eval216/score_all 完全一致）。

【为什么写】gate.ps1 原来用 System.Drawing 逐像素 GetPixel，有两个口径问题：
  ① 亮度用 Rec.709 加权（0.2126/0.7152/0.0722），而 eval216 / score_all / 历史 216 基线
     （pin25 94.88、pin30 101.78、pin32 105.41）全用**三通道等权均值**；
  ② 过曝判据用"加权亮度 ≥250"，而历史口径是"**三通道同时 ≥250**"。
两者叠在一起，同一张图会得出不同结论 —— 实测 pin34 的 D6_02 下：gate 报 mean=40.3（PASS）、
score_all 报 39.67（FAIL），差 0.6 就跨过 40 这条线。判据只能有一个口径，这里统一到历史口径。

用法:
  python shot_score.py <目录> [--json out.json]
输出 JSON：{count, worst_over, worst_over_name, worst_dark, worst_dark_name, dark:[...], frames:[...]}
"""
import glob
import json
import os
import sys

import numpy as np
from PIL import Image

MEAN_MIN = 40.0
OVER_MAX = 25.0


def score(path):
    """三通道等权均值 + 三通道同时≥250 的占比。"""
    a = np.asarray(Image.open(path).convert('RGB')).astype(np.float32)
    mean = float(a.mean())
    over = float(np.all(a >= 250, axis=2).mean())
    return round(mean, 2), round(over, 4)


def main():
    d = sys.argv[1]
    out = None
    if '--json' in sys.argv:
        out = sys.argv[sys.argv.index('--json') + 1]
    files = sorted(glob.glob(os.path.join(d, '**', '*.png'), recursive=True))
    if not files:
        print('没有 png：%s' % d)
        return 1

    frames = []
    for f in files:
        m, o = score(f)
        frames.append({'file': os.path.basename(f), 'mean': m, 'over': o})

    worst_over = max(frames, key=lambda r: r['over'])
    worst_dark = min(frames, key=lambda r: r['mean'])
    dark = [r for r in frames if r['mean'] < MEAN_MIN]
    res = {
        'count': len(frames),
        'worst_over': worst_over['over'], 'worst_over_name': worst_over['file'],
        'worst_dark': worst_dark['mean'], 'worst_dark_name': worst_dark['file'],
        'dark_count': len(dark), 'dark_min': MEAN_MIN, 'over_max': OVER_MAX,
        'group_mean': round(float(np.mean([r['mean'] for r in frames])), 2),
        'dark': dark,
        'frames': frames,
    }
    if out:
        json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('帧数 %d / 整组 mean %.2f / 最暗 %.2f (%s) / 最曝 %.2f%% (%s) / 暗片 %d' % (
        res['count'], res['group_mean'], res['worst_dark'], res['worst_dark_name'],
        res['worst_over'] * 100, res['worst_over_name'], res['dark_count']))
    return 0


if __name__ == '__main__':
    sys.exit(main())