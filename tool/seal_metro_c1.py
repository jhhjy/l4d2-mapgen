# -*- coding: utf-8 -*-
"""给 metro_c1 删外圈装饰刷体并加六面密封盒，尝试补出 .prt。
外圈刷体（|x| 或 |y| > 4560）会和密封盒相交，先移除；可玩区内刷体全部保留。
六面盒贴住原图主地板边缘（±4555），用 -notjunc 编译避开 T-junction 报错。
"""
from pathlib import Path

import srctools.vmf as vmf
from srctools.math import Vec

WS = Path(r'C:\Users\<user>\Documents\agent-workspace\default-workspace')
SRC = WS / 'maps' / 'campaign' / 'metro_c1.vmf'
DST = WS / 'maps' / 'campaign' / '_seal' / 'metro_c1.vmf'

DST.parent.mkdir(parents=True, exist_ok=True)
map_obj = vmf.VMF.parse(SRC)

# 先删外圈装饰刷体，避免盒子与它们相交。
removed = 0
for brush in list(map_obj.iter_wbrushes()):
    lo, hi = brush.get_bbox()
    if max(abs(lo.x), abs(hi.x), abs(lo.y), abs(hi.y)) > 4560:
        map_obj.brushes.remove(brush)
        removed += 1
print(f'移除越界刷体 {removed} 个')

source = next(b for b in map_obj.iter_wbrushes() if b.id == 3073)
src_lo, src_hi = source.get_bbox()
src_d = (src_hi.x - src_lo.x, src_hi.y - src_lo.y, src_hi.z - src_lo.z)
base_id = max(b.id for b in map_obj.iter_wbrushes()) + 1


def transformed_sides(perm, dst_lo, dst_hi):
    """按 perm 选源轴并缩放到目标包围盒，返回六个 Side。"""
    dst_d = (dst_hi[0] - dst_lo[0], dst_hi[1] - dst_lo[1], dst_hi[2] - dst_lo[2])

    def tf(p):
        vals = [p.x, p.y, p.z]
        q = [vals[i] for i in perm]
        return Vec(
            dst_lo[0] + (q[0] - src_lo[perm[0]]) / src_d[perm[0]] * dst_d[0],
            dst_lo[1] + (q[1] - src_lo[perm[1]]) / src_d[perm[1]] * dst_d[1],
            dst_lo[2] + (q[2] - src_lo[perm[2]]) / src_d[perm[2]] * dst_d[2],
        )

    return [vmf.Side(map_obj, [tf(Vec(*p)) for p in side.planes],
                     mat='TOOLS/TOOLSSKYBOX') for side in source.sides]


def translated_sides(dz):
    """只做 z 平移，用于地板/天花板，保持原刷体六个面。"""
    return [vmf.Side(map_obj, [Vec(p[0], p[1], p[2] + dz) for p in side.planes],
                     mat='TOOLS/TOOLSNODRAW') for side in source.sides]


# 四面墙：x/y 落在 ±4555..4587，z -2200..3900。
W = transformed_sides((2, 0, 1), (-4555, -4555, -2200), (-4523, 4555, 3900))
E = transformed_sides((2, 0, 1), (4523, -4555, -2200), (4555, 4555, 3900))
S = transformed_sides((1, 2, 0), (-4555, -4555, -2200), (4555, -4523, 3900))
N = transformed_sides((1, 2, 0), (-4555, 4523, -2200), (4555, 4555, 3900))
# 底/顶：源刷体主地板 z=-160..0 平移到 -2200 和 3868。
F = translated_sides(-2040)
C = translated_sides(3868)

for i, sides in enumerate((W, E, S, N, F, C), start=1):
    map_obj.add_brush(vmf.Solid(map_obj, id=base_id + i, sides=sides))

with DST.open('w', encoding='utf-8') as f:
    map_obj.export(f)
print(f'{DST} 已写入，刷体 {len(list(map_obj.iter_wbrushes()))} 个，新增 6 面')
