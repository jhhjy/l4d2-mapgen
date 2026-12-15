# -*- coding: utf-8 -*-
import re, sys
sys.path.insert(0, r"D:\L4D2_Work\_r526\qprobe")
import qprobe as Q
VMF = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin30\golden_medium_wall_pin30.vmf"
raw = open(VMF, encoding='utf-8', errors='replace').read()
from collections import Counter
cls = Counter()
doors = []
for (s0, ob, cb) in Q.blocks(raw, 'entity'):
    blk = raw[ob:cb+1]
    c = Q.keyval(blk, 'classname') or '?'
    cls[c] += 1
    if 'door' in c or 'rescue' in (Q.keyval(blk,'targetname') or '') or 'checkpoint' in (Q.keyval(blk,'model') or ''):
        doors.append((c, Q.keyval(blk,'model'), Q.keyval(blk,'origin'), Q.keyval(blk,'angles'), Q.keyval(blk,'targetname')))
print("总实体 %d" % sum(cls.values()))
for k, v in cls.most_common(14):
    print("  %-28s %d" % (k, v))
print("\n门/救援相关实体：")
for d in doors:
    print("  %s" % (d,))
print("\n道具/门相关 classname 里含 door 的：", [k for k in cls if 'door' in k.lower()])
