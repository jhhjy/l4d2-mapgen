# -*- coding: utf-8 -*-
"""盘点 maze_ascent.vmf 的出生点、道具、灯光和安全屋附近实体，供 v6 选点。"""
from collections import Counter
from pathlib import Path
from srctools.vmf import VMF

p = Path(r'C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_ascent.vmf')
vmf = VMF.parse(str(p))

counts = Counter(ent['classname'] for ent in vmf.entities)
print('--- class counts ---')
for k, v in counts.most_common():
    print(f'{k}: {v}')

print('--- info_zombie_spawn ---')
for ent in vmf.entities:
    if ent['classname'] == 'info_zombie_spawn':
        print(dict(ent.items()))

print('--- prop_static models ---')
models = Counter(ent['model'] for ent in vmf.entities if ent['classname'] == 'prop_static')
for k, v in models.most_common():
    print(f'{v:4d}  {k}')

print('--- lights ---')
for ent in vmf.entities:
    if ent['classname'] == 'light':
        print('light', ent['origin'], 'color', ent['_light'])

print('--- safehouse area brushes ---')
for i, br in enumerate(vmf.brushes):
    try:
        lo, hi = br.get_bbox()
    except Exception:
        continue
    if 2200 <= lo.x <= 2900 and 3950 <= lo.y <= 4500 and 1400 <= lo.z <= 2000:
        mats = sorted({side.mat for side in br.sides})
        print(f'brush {i}: ({lo.x:.0f},{lo.y:.0f},{lo.z:.0f})-({hi.x:.0f},{hi.y:.0f},{hi.z:.0f}) mats={mats}')
