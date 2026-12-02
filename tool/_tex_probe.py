# -*- coding: utf-8 -*-
"""从 L4D2 的 pak01_dir.vpk 里抽取候选门板/墙面材质的首张图，输出平均色和 PNG。
只做视觉排查，不改游戏文件。"""
from io import BytesIO
from pathlib import Path
from srctools.vpk import VPK
from srctools.vtf import VTF

PAK = r'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk'
OUT = Path(r'C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\tex_probe')
OUT.mkdir(parents=True, exist_ok=True)

# 候选材质：门板、发电机的 prodventa、混凝土墙、岩石
MATS = [
    'metal/metal_door_01',
    'metal/prodventa',
    'metal/metaldoor028a',
    'metal/metaldoor066a',
    'metal/door04',
    'concrete/concrete_wall_01',
    'concrete/concrete_wall_04',
    'nature/blendrockcavewall',
]

vpk = VPK(PAK)
# VPK 里能直接把文件名映射成 FileInfo，避免遍历十万条
by_name = {x.filename.lower(): x for x in vpk}
for mat in MATS:
    key = f'materials/{mat}.vtf'.lower()
    ent = by_name.get(key)
    if ent is None:
        print(f'{mat}: 缺少 {key}')
        continue
    try:
        vtf = VTF.read(BytesIO(ent.read()))
        pil = vtf.get(mipmap=0).to_PIL()
        out = OUT / (mat.replace('/', '_') + '.png')
        pil.save(out)
        # 用缩略图算平均色，避开边缘黑边
        small = pil.convert('RGB').resize((16, 16))
        pixels = list(small.getdata())
        avg = tuple(sum(c[i] for c in pixels) // len(pixels) for i in range(3))
        print(f'{mat}: {pil.size} avgRGB={avg} -> {out.name}')
    except Exception as exc:
        print(f'{mat}: 读取失败 {type(exc).__name__}: {exc}')
