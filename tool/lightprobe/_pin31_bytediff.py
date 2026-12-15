# -*- coding: utf-8 -*-
"""独立字节级复核：pin30 → pin31 只差一段，且那段就是被删的那笔刷。
不 import 生成脚本，纯按字节比。"""
import hashlib, os, sys
A = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin30\golden_medium_wall_pin30.vmf"
B = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin31\golden_medium_wall_pin31.vmf"
a = open(A, 'rb').read()
b = open(B, 'rb').read()
n = min(len(a), len(b))
pfx = 0
while pfx < n and a[pfx] == b[pfx]:
    pfx += 1
sfx = 0
while sfx < n - pfx and a[len(a)-1-sfx] == b[len(b)-1-sfx]:
    sfx += 1
mid_a = a[pfx:len(a)-sfx]
mid_b = b[pfx:len(b)-sfx]
print("pin30 %d B  sha %s" % (len(a), hashlib.sha256(a).hexdigest()))
print("pin31 %d B  sha %s" % (len(b), hashlib.sha256(b).hexdigest()))
print("公共前缀 %d B  公共后缀 %d B" % (pfx, sfx))
print("pin30 中段 %d B / pin31 中段 %d B （中段才是差异区）" % (len(mid_a), len(mid_b)))
print("中段首 80 字符：%r" % mid_a[:80].decode('utf-8', 'replace'))
print("中段含 -1042.76：%s   含 -1030.76：%s   含 id 3998：%s" % (
    b'-1042.76' in mid_a, b'-1030.76' in mid_a, b'"id" "3998"' in mid_a))
print("前后缀之和 == pin31 全长：", pfx + sfx == len(b))
