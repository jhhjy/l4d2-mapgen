# 只读解析：列出麦丛实体位置，按 600u 聚类，输出每片麦田的中心/范围/离 p1、p2 的距离。
import math
from srctools.vmf import VMF

vmf = VMF.parse(r"..\maps\campaign\wheat_c1.vmf")
pts = []
for ent in vmf.entities:
    if ent['model'] == "models/props_foliage/wheat_field_s01.mdl":
        o = str(ent['origin']).split()
        pts.append((float(o[0]), float(o[1]), float(o[2])))
print("麦丛总数", len(pts))
clusters = []
for x, y, z in pts:
    for c in clusters:
        if math.hypot(c['cx'] - x, c['cy'] - y) < 700:
            c['xs'].append(x); c['ys'].append(y); c['zs'].append(z)
            c['cx'] = sum(c['xs'])/len(c['xs']); c['cy'] = sum(c['ys'])/len(c['ys'])
            break
    else:
        clusters.append({'cx': x, 'cy': y, 'xs': [x], 'ys': [y], 'zs': [z]})
p1 = (-1420.47, -3167.45)
p2 = (2740.0, 1045.0)
for i, c in enumerate(clusters, 1):
    w = max(c['xs']) - min(c['xs']); h = max(c['ys']) - min(c['ys'])
    d1 = math.hypot(c['cx']-p1[0], c['cy']-p1[1]); d2 = math.hypot(c['cx']-p2[0], c['cy']-p2[1])
    print(f"田{i}: 中心=({c['cx']:.0f},{c['cy']:.0f}) 范围={w:.0f}x{h:.0f} z={min(c['zs']):.0f}..{max(c['zs']):.0f} 丛={len(c['xs'])} d_p1={d1:.0f} d_p2={d2:.0f}")
