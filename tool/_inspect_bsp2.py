# -*- coding: utf-8 -*-
from srctools.bsp import BSP

p = r'C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_ascent.bsp'
b = BSP(p)
f = b.faces[0]
print('face type', type(f))
print('face attrs', [a for a in dir(f) if not a.startswith('_')])
print(f)
print('planes0', b.planes[0], type(b.planes[0]), [a for a in dir(b.planes[0]) if not a.startswith('_')])
print('texinfo0', b.texinfo[0], [a for a in dir(b.texinfo[0]) if not a.startswith('_')])
print('vertexes', len(b.vertexes), type(b.vertexes[0]), b.vertexes[0])
print('surfedges', len(b.surfedges), b.surfedges[:10])
print('brush count', len(b.brushes), type(b.brushes[0]), [a for a in dir(b.brushes[0]) if not a.startswith('_')])
