# r534_door_bbox.py —— 定位首图那扇 func_door_rotating 的真实坐标（按 entity 分块 + 平面三点取包围盒）
import re

p = r'D:\L4D2_Work\_r517\rp5_takeover\r530_first_min.vmf'
text = open(p, 'r', encoding='utf-8', errors='replace').read()

# 老式 VMF：每个实体以单独一行 entity 开头，按此切块
chunks = re.split(r'\nentity\n', text)
PLANE = re.compile(r'"plane"\s+"\(\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*\)\s+\(\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*\)\s+\(\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*\)"')

for c in chunks:
    if '"func_door_rotating"' not in c:
        continue
    xs, ys, zs = [], [], []
    for t in PLANE.findall(c):
        xs += [float(t[0]), float(t[3]), float(t[6])]
        ys += [float(t[1]), float(t[4]), float(t[7])]
        zs += [float(t[2]), float(t[5]), float(t[8])]
    print('平面数', len(xs))
    if xs:
        print('门包围盒 X %.1f~%.1f  Y %.1f~%.1f  Z %.1f~%.1f' % (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)))
        print('门中心 %.1f %.1f %.1f' % ((min(xs)+max(xs))/2.0, (min(ys)+max(ys))/2.0, (min(zs)+max(zs))/2.0))
    break
