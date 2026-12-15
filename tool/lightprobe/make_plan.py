# -*- coding: utf-8 -*-
"""从 plan_v6.json 里摘出指定机位的机位计划，生成诊断批次（pin29_diag）。

为什么
------
pin29 一次要验证三件事：整体 ambient 抬升有没有把整组 mean 抬进 [100,160]、
三个深阴影机位（D2_03 / D4_05 / D6_02）补的漫射灯够不够、D1 有没有被抬爆。
先拍 4 台 × 6 向 = 24 张，比直接跑满 216 张（约 75 分钟）省一大截。

用法
----
python make_plan.py <plan_v6.json> <输出json> D1_01,D2_03,D4_05,D6_02
"""
import json
import sys


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    src, dst, tags = sys.argv[1], sys.argv[2], sys.argv[3].split(',')

    with open(src, 'r', encoding='utf-8') as fh:
        d = json.load(fh)

    want = set(t.strip() for t in tags)
    keep = [c for c in d['cameras'] if str(c.get('tag')) in want]
    d['cameras'] = keep
    d.setdefault('meta', {})
    d['meta'] = dict(d['meta'])
    d['meta']['subset'] = ','.join(sorted(want))
    d['meta']['count'] = len(keep)

    with open(dst, 'w', encoding='utf-8') as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1)

    print('写入 %s，机位 %d 台 / %d 张' % (dst, len(keep), len(keep)))
    for c in keep:
        print('   %-8s %s' % (c.get('tag'), c.get('origin')))
    return 0


if __name__ == '__main__':
    sys.exit(main())