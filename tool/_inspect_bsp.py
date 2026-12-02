# -*- coding: utf-8 -*-
from srctools.bsp import BSP
import os

p = r'C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_ascent.bsp'
b = BSP(p)
print('BSP loaded', p)
print('attrs:', [a for a in dir(b) if not a.startswith('_')])
for name in ('faces', 'verts', 'planes', 'texinfo', 'dispinfos'):
    obj = getattr(b, name, None)
    print(name, type(obj), len(obj) if hasattr(obj, '__len__') else obj)
