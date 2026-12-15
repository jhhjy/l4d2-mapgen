# -*- coding: utf-8 -*-
"""粗对比两个 VMF：实体类名计数、材质计数、关键键值差异。
用来判断 _test_skylight.vmf 到底在 pin27 基础上加了什么。
用法: python vmf_quickdiff.py <a.vmf> <b.vmf>
"""
import collections
import re
import sys


def scan(path):
    text = open(path, 'rb').read().decode('latin-1')
    cls = collections.Counter(re.findall(r'"classname"\s+"([^"]+)"', text))
    mats = collections.Counter(re.findall(r'"material"\s+"([^"]+)"', text))
    kv = {}
    for k in ('fogend', 'farz', 'fogmaxdensity', '_ambient', '_light'):
        m = re.search(r'"%s"\s+"([^"]*)"' % k, text)
        if m:
            kv[k] = m.group(1)
    return text, cls, mats, kv


def main():
    a, b = sys.argv[1], sys.argv[2]
    ta, ca, ma, ka = scan(a)
    tb, cb, mb, kb = scan(b)
    print('A %s  %d 字节' % (a.split('\\')[-1], len(ta)))
    print('B %s  %d 字节' % (b.split('\\')[-1], len(tb)))
    print()
    print('实体类名差异（B-A）：')
    for k in sorted(set(ca) | set(cb)):
        d = cb.get(k, 0) - ca.get(k, 0)
        if d:
            print('  %-28s %+d  (A=%d B=%d)' % (k, d, ca.get(k, 0), cb.get(k, 0)))
    print()
    print('材质差异（B-A，只列 |Δ|>=10）：')
    for k in sorted(set(ma) | set(mb)):
        d = mb.get(k, 0) - ma.get(k, 0)
        if abs(d) >= 10:
            print('  %-40s %+d  (A=%d B=%d)' % (k, d, ma.get(k, 0), mb.get(k, 0)))
    print()
    print('关键键值：')
    for k in sorted(set(ka) | set(kb)):
        if ka.get(k) != kb.get(k):
            print('  %-16s A=%s  B=%s' % (k, ka.get(k), kb.get(k)))
    return 0


if __name__ == '__main__':
    sys.exit(main())