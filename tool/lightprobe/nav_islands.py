# -*- coding: utf-8 -*-
"""nav 分量体检：把非主分量按"有多大、在什么高度"分组，判断它们是什么东西。

【为什么写】raw 生成器图（seed 1002）main_ratio 只有 0.868、212 个分量，而手工修过的首图
是 0.9642 / 54 个。要决定"是修几何还是删无关区"，先得看清那 1,624 个游离区到底是什么：
  - 如果集中在低 z（贴地）→ 是封闭院落/室内，得开门；
  - 如果集中在高 z（屋顶/檐口）→ 是可走屋顶，属于几何缺陷，得封；
  - 如果每个只有 3~8 个区、散布全图 → 是街具（护栏/花坛/台阶）卡出来的碎口袋，删掉最省事。

用法: python nav_islands.py <nav.json> [--top 15]
"""
import json
import statistics
import sys


def main():
    p = sys.argv[1]
    top = 15
    if '--top' in sys.argv:
        top = int(sys.argv[sys.argv.index('--top') + 1])
    d = json.load(open(p, encoding='utf-8'))
    cs = d['components_all']
    main_c = cs[0]
    others = cs[1:]
    total_other = sum(c['area_count'] for c in others)
    print('总量 %d 区 / %d 分量；主分量 %d 区；游离 %d 区（%.1f%%）' % (
        d['areas'], d['components'], main_c['area_count'], total_other,
        100.0 * total_other / max(1, d['areas'])))

    buckets = {'<=4': 0, '5-16': 0, '17-64': 0, '65-256': 0, '>256': 0}
    zbin = {'<200': 0, '200-400': 0, '400-600': 0, '>=600': 0}
    for c in others:
        n = c['area_count']
        k = '<=4' if n <= 4 else '5-16' if n <= 16 else '17-64' if n <= 64 else '65-256' if n <= 256 else '>256'
        buckets[k] += n
        z = c['z_mean']
        zk = '<200' if z < 200 else '200-400' if z < 400 else '400-600' if z < 600 else '>=600'
        zbin[zk] += n
    print('按分量大小（区数）：', buckets)
    print('按平均高度（区数）：', zbin)
    zs = [c['z_mean'] for c in others for _ in range(min(c['area_count'], 1))]
    if zs:
        print('分量 z 中位数 %.1f / 最小 %.1f / 最大 %.1f' % (statistics.median(zs), min(zs), max(zs)))

    print('\n--- 最大的 %d 个游离分量 ---' % top)
    for c in sorted(others, key=lambda c: -c['area_count'])[:top]:
        b = c['bbox']
        print('  %5d 区  z≈%7.1f  x[%8.1f,%8.1f] y[%8.1f,%8.1f]' % (
            c['area_count'], c['z_mean'], b['x_min'], b['x_max'], b['y_min'], b['y_max']))
    return 0


if __name__ == '__main__':
    sys.exit(main())