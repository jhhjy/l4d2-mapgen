# -*- coding: utf-8 -*-
import json, sys
from pathlib import Path
sys.path.insert(0, r'C:\Users\<user>\Documents\agent-workspace\default-workspace\tool')
import r423_exposure as ex
base = {'c1': (171.4, 20.20), 'c2': (168.8, 15.94), 'c3': (131.3, 4.55)}
rows = []
for c, (bl, bc) in base.items():
    p = Path(r'D:\L4D2_Work\shots\r339_all15_metro_r426m_' + c + '.png')
    m = ex.measure(p)
    m['level'] = c; m['base_lum'] = bl; m['base_clip'] = bc
    m['drop_pct'] = round((bc - m['clip_pct']) / bc * 100, 1)
    rows.append(m)
    print('%s: %s -> lum=%.1f clip=%.2f%%  drop=%.1f%%  bytes=%d' % (c, ('%.1f/%.2f%%' % (bl, bc)), m['lum'], m['clip_pct'], m['drop_pct'], m['bytes']))
out = Path(r'D:\L4D2_Work\R426_build\r426_metro_exposure.json')
out.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding='utf-8')
print('WROTE', out)
