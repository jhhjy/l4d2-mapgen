# -*- coding: utf-8 -*-
"""校验单图 VMF / BSP 实体文本。"""
import re
import struct
import sys

vp = sys.argv[1]
bp = sys.argv[2]
names = sys.argv[3:]

t = open(vp, encoding='utf-8', newline='').read()
print('VMF entity blocks', len(re.findall(r'entity\s*\{', t)))
for n in names:
    m = re.search(r'entity\s*\{[^{}]*"targetname" "' + re.escape(n) + r'"[^{}]*\}', t, re.S)
    print(n, 'VMF', bool(m), re.findall(r'"origin" "[^"]+"', m.group(0)) if m else '')

d = open(bp, 'rb').read()
off, ln, _, _ = struct.unpack_from('<iii4s', d, 12)
e = d[off:off + ln].decode('latin-1')
print('BSP size', len(d), 'ENT', ln, 'blocks', len(re.findall(r'\{[^{}]*\}', e)))
for n in names:
    m = re.search(r'\{[^{}]*"targetname" "' + re.escape(n) + r'"[^{}]*\}', e, re.S)
    print(n, 'BSP', e.count(n), re.findall(r'"origin" "[^"]+"', m.group(0)) if m else '')
