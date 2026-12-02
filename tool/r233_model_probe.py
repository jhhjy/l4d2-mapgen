# -*- coding: utf-8 -*-
"""R233 诊断：读取 puddle 模型的顶点 z 分布、材质与包围盒。"""
from srctools.mdl import MDL
for name in ("urban_puddle_model01a","urban_puddle_model02a","urban_puddle_model03a"):
    path = rf"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\models\effects\{name}.mdl"
    try:
        m = MDL(path)
    except Exception as e:
        print(name, "ERR", type(e).__name__, e)
        continue
    print("---", name, "flags", m.header.flags, "bbox", m.header.min, m.header.max)
    print("mats", [mat.name for mat in m.materials])
    # 兼容不同 srctools 版本：优先 vertices，其次 vertex_positions
    verts = getattr(m, "vertices", None)
    print("vertices_attr", type(verts), len(verts) if verts is not None else None)
    if verts:
        zs = [getattr(v, "z", None) for v in verts]
        zs = [z for z in zs if z is not None]
        if zs:
            print("VERT_Z", min(zs), max(zs), "N", len(zs))
