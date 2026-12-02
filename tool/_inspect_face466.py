# -*- coding: utf-8 -*-
from srctools.bsp import BSP
from srctools.math import Vec

p = r'C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_ascent.bsp'
b = BSP(p)
for fi in (466, 462, 442, 41, 28, 26, 18):
    f = b.faces[fi]
    print(f'--- face {fi} hammer={f.hammer_id} mat={f.texinfo.mat} plane={f.plane.normal} d={f.plane.dist}')
    for e in f.edges:
        print('   ', e.a, '->', e.b)
print('--- brush 267 ---')
# find bmodel? brush sides; print all brushes with a side mat prodventa
for bi, br in enumerate(b.brushes):
    mats = [s.texinfo.mat for s in br.sides if getattr(s, 'texinfo', None)]
    if any('prodventa' in str(m) for m in mats):
        print('brush', bi, 'contents', br.contents, 'sides', len(br.sides))
        for s in br.sides:
            print('  ', s.plane.normal, s.plane.dist, getattr(s.texinfo, 'mat', None))
