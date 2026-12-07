# -*- coding: utf-8 -*-
import json, sys
from pathlib import Path
sys.path.insert(0, r'C:\Users\<user>\Documents\agent-workspace\default-workspace\tool')
import r423_exposure as ex
p = Path(r'D:\L4D2_Work\shots\r339_all15_metro_r426m_c1.png')
m = ex.measure(p)
print(json.dumps(m, ensure_ascii=False))
base_lum, base_clip = 171.4, 20.20
print('LUM=%.1f CLIP=%.2f%%  vs 基线 %.1f/%.2f%%  裁剪降幅=%.1f%%' % (m['lum'], m['clip_pct'], base_lum, base_clip, (base_clip-m['clip_pct'])/base_clip*100))
