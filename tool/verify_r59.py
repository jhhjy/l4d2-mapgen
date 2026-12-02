# -*- coding: utf-8 -*-
"""第59轮正式包校验：天空/雾/剪影、lighting 未变、nav 未变、VMF 一致。"""
from __future__ import annotations
import hashlib, json
from pathlib import Path
from srctools.bsp import BSP
from srctools.vmf import VMF

ROOT = Path(__file__).resolve().parent.parent
MAPS = ROOT / 'maps'
CAMP = MAPS / 'campaign'
NAMES = ['wheat_c1', 'wheat_c2', 'wheat_c3']
KEYS = ['LIGHTING', 'NAV', 'ENTITIES', 'TEXDATA', 'VISIBILITY']

def h(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()[:16]

out = {}
for n in NAMES:
    cur = BSP(MAPS / f'{n}.bsp')
    old = BSP(MAPS / f'{n}.bsp.bak-r59')
    lumps = {}
    for k in KEYS:
        c = next((l.data for l in cur.lumps.values() if l.type.name == k), b'')
        o = next((l.data for l in old.lumps.values() if l.type.name == k), b'')
        lumps[k] = {'old_len': len(o), 'new_len': len(c), 'old_sha': h(o), 'new_sha': h(c), 'same': o == c}
    props = [e for e in cur.ents.entities if str(e.get('targetname', '')).startswith('og_r59_clutter_')]
    trigger = sum(1 for e in cur.ents.entities if e['classname'] == 'trigger_changelevel')
    fog = next(e for e in cur.ents.entities if e['classname'] == 'env_fog_controller')
    vmf = VMF.parse(CAMP / f'{n}.vmf')
    vprops = sum(1 for e in vmf.entities if str(e.get('targetname', '')).startswith('og_r59_clutter_'))
    out[n] = {
        'size': (MAPS / f'{n}.bsp').stat().st_size,
        'sha256': hashlib.sha256((MAPS / f'{n}.bsp').read_bytes()).hexdigest().upper(),
        'sky': cur.ents.spawn.get('skyname'),
        'fog': {k: fog[k] for k in ('fogcolor', 'fogcolor2', 'fogstart', 'fogend', 'fogmaxdensity')},
        'props_bsp': len(props), 'props_vmf': vprops,
        'models': sorted({e['model'] for e in props}),
        'trigger_changelevel': trigger,
        'lumps': lumps,
    }
print(json.dumps(out, ensure_ascii=False, indent=1))
(ROOT / 'reports' / 'r59_verify.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
