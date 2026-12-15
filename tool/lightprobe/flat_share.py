# -*- coding: utf-8 -*-
"""量化"平板感"：统计画面里局部完全平坦的像素占比，用来验 R562 的玻璃/屋面观感改动。

【为什么写】"整格均匀发光""瓦条像竹席"这类问题用 mean 看不出来（mean 只反映亮度），
但它们在像素上表现为大片"5x5 邻域几乎无变化"的区域。所以定义：
    flat_share = 5x5 局部标准差 < 2.0 的像素占比
均匀发光平板会让 flat_share 明显升高；加了窗框/内腔/遮挡后应下降。
配套再看 mean 与 high_freq（拉普拉斯方差），三者一起判断"是不是靠压暗换来的假改善"。

用法:
  python flat_share.py <png 或 目录> [--json out.json]
"""
import glob
import json
import os
import sys

import numpy as np
from PIL import Image


def stats(path):
    a = np.asarray(Image.open(path).convert('RGB')).astype(np.float32)
    g = a.mean(axis=2)
    # 5x5 局部均值与局部方差（用积分图不够直观，这里直接 reshape 求，720p 也很快）
    k = 5
    pad = k // 2
    gp = np.pad(g, pad, mode='edge')
    win = np.lib.stride_tricks.sliding_window_view(gp, (k, k))
    local_std = win.reshape(g.shape[0], g.shape[1], -1).std(axis=2)
    flat = float((local_std < 2.0).mean())
    # 拉普拉斯方差（清晰度/细节量）
    lap = (gp[1:-1, :-2] + gp[1:-1, 2:] + gp[:-2, 1:-1] + gp[2:, 1:-1] - 4 * gp[1:-1, 1:-1])
    return {'file': os.path.basename(path),
            'mean': round(float(g.mean()), 2),
            'flat_share': round(flat, 4),
            'high_freq': round(float(lap.var()), 1)}


def main():
    tgt = sys.argv[1]
    out = None
    if '--json' in sys.argv:
        out = sys.argv[sys.argv.index('--json') + 1]
    if os.path.isdir(tgt):
        files = sorted(glob.glob(os.path.join(tgt, '**', '*.png'), recursive=True))
    else:
        files = [tgt]
    rows = [stats(f) for f in files]
    print('%-52s %8s %10s %10s' % ('file', 'mean', 'flat%', 'highfreq'))
    for r in rows:
        print('%-52s %8.2f %9.2f%% %10.1f' % (r['file'][:52], r['mean'], r['flat_share'] * 100, r['high_freq']))
    if rows:
        print('')
        print('整组 mean %.2f / flat %.2f%% / highfreq %.1f' % (
            np.mean([r['mean'] for r in rows]),
            np.mean([r['flat_share'] for r in rows]) * 100,
            np.mean([r['high_freq'] for r in rows])))
    if out:
        json.dump(rows, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('已写 %s' % out)
    return 0


if __name__ == '__main__':
    sys.exit(main())