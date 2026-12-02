# -*- coding: utf-8 -*-
"""用 srctools 读取 BSP，确认 lump 表与实体能被解析。"""
import sys
from srctools.bsp import BSP

p = sys.argv[1]
b = BSP(p)
print('BSP object', type(b))
print('version', b.version)
print('lumps', len(b.lumps))
for i, lump in enumerate(b.lumps[:8]):
    print(i, lump)
print('entities bytes', len(b.lumps[0].data) if hasattr(b.lumps[0], 'data') else 'n/a')
