# -*- coding: utf-8 -*-
"""打印 plan_v6.json 的机位分布（结构：{meta, cameras:[{name/tag, origin:[x,y,z], yaw, pitch}]}）。
用于给补光灯选址：先看每个区块机位的高度与平面分布。
"""
import collections
import json

P = r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\shots_v6\plan_v6.json"

with open(P, 'r', encoding='utf-8') as fh:
    d = json.load(fh)

cams = d['cameras']
print('机位总数', len(cams))
print()

by = collections.defaultdict(list)
for c in cams:
    nm = str(c.get('tag') or c.get('name') or '')
    by[nm.split('_')[0]].append(c)

for k in sorted(by):
    zs = [float(c['origin'][2]) for c in by[k]]
    print('%s  %d 台   高度 %.0f ~ %.0f' % (k, len(by[k]), min(zs), max(zs)))
    for c in sorted(by[k], key=lambda x: str(x.get('tag'))):
        x, y, z = [float(v) for v in c['origin']]
        print('    %-8s (%8.1f, %8.1f, %6.1f)  yaw=%s' % (
            c.get('tag'), x, y, z, c.get('yaw')))
    print()