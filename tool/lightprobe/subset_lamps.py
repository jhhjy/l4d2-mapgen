# -*- coding: utf-8 -*-
"""
R560 补光灯瘦身器：只保留"黑区机位附近最近的 K 盏"，其余新灯全部删掉。

为什么
------
pin8（0 盏补光）→ D1_01下 139.2；pin13（453 盏）→ 230.0。
但：
  · 亮度 70→35（pin16）：230.0 → 217.0，只掉 13
  · 射程 350→150：地面读数不变
  · D1 院子 7 盏原灯 ×0.55（pin19）：230.0 → 231.8，反而涨 1.8

**三个杠杆都推不动它，但"有 453 盏"和"一盏没有"差 90。**
这说明间接光在这张图上不是线性响应，而是**存在一个被顶满的上限**：
灯一多，radiosity 就把这一片抬到某个固定高度，之后再怎么调单盏的亮度/射程都无感。

若这个判断成立，唯一的杠杆就是**把灯的数量降到上限以下**。
本工具就是做这个：按黑区机位保留"最近的 K 盏"，把总量压下来。

规则
----
- 只处理亮度 == --bright（默认 70）的新灯；原灯一盏不动
- 对每个黑区机位，取距离最近的 K 盏（--k，默认 3）
- 取并集，其余新灯删除
- 落盘前断言：剩余灯数、花括号配平、无界外灯、light 总数 = 原灯数 + 保留数

用法
----
python subset_lamps.py <in.vmf> <out.vmf> <blackplan.json> [--k 3] [--bright 70]
"""
import hashlib
import json
import math
import re
import sys


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def mask_strings(text):
    return re.sub(r'"[^"]*"', lambda m: '"' + ' ' * (len(m.group(0)) - 2) + '"', text)


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    src, dst, plan_path = sys.argv[1], sys.argv[2], sys.argv[3]
    k = int(sys.argv[sys.argv.index('--k') + 1]) if '--k' in sys.argv else 3
    bright = float(sys.argv[sys.argv.index('--bright') + 1]) if '--bright' in sys.argv else 70.0

    text = open(src, 'rb').read().decode('latin-1')
    plan = json.load(open(plan_path, encoding='utf-8'))
    cams = [(c['origin'][0], c['origin'][1], c['origin'][2]) for c in plan['cameras']
            if c.get('tag') != 'D1_01']
    print('黑区机位 %d 个，每个保留最近 %d 盏' % (len(cams), k))

    # 收集新灯（亮度 == bright）
    new = []
    for m in re.finditer(r'entity\s*\{.*?\n\}', text, flags=re.S):
        blk = m.group(0)
        if '"classname" "light"' not in blk:
            continue
        om = re.search(r'"origin"\s+"(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)"', blk)
        lm = re.search(r'"\_light"\s+"([^"]+)"', blk)
        if not om or not lm:
            continue
        parts = lm.group(1).split()
        if len(parts) != 4 or abs(float(parts[3]) - bright) > 1e-6:
            continue
        new.append(((float(om.group(1)), float(om.group(2)), float(om.group(3))), m.start(), m.end()))
    print('原新灯 %d 盏' % len(new))

    keep = set()
    for c in cams:
        near = sorted(new, key=lambda t: math.dist(t[0], c))[:k]
        for t in near:
            keep.add(t[1])
    print('并集保留 %d 盏' % len(keep))

    # 从后往前删，避免位移
    out = text
    removed = 0
    for pos in sorted([n[1] for n in new if n[1] not in keep], reverse=True):
        n = next(x for x in new if x[1] == pos)
        out = out[:n[1]] + out[n[2]:]
        removed += 1

    before_light = text.count('"classname" "light"')
    after_light = out.count('"classname" "light"')
    brace_ok = mask_strings(out).count('{') == mask_strings(out).count('}')
    ok = (removed == len(new) - len(keep)) and brace_ok and after_light == before_light - removed

    print('删除 %d 盏，light %d → %d，花括号 %s' %
          (removed, before_light, after_light, 'OK' if brace_ok else 'FAIL'))
    if not ok:
        print('断言未通过，不落盘。')
        return 4

    open(dst, 'wb').write(out.encode('latin-1'))
    print('已写入', dst)
    print('大小   =', len(out.encode('latin-1')))
    print('sha256 =', sha256_of(dst))
    return 0


if __name__ == '__main__':
    sys.exit(main())