# -*- coding: utf-8 -*-
# 用途：扫 maze_alone.vmf 里 worldspawn 的所有 brush（solid/side/plane 的顶点），
#      统计整张图的几何包围盒；同时单独找出「水平朝上的大面」（就是地板），
#      看地板到底覆盖到 y 多少，以判定 y<0 的出生区是不是悬空。
# 只读，不改文件。

import re

VMF = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_alone.vmf"

# 匹配 plane 里的三个点：(x y z) (x y z) (x y z)
PLANE_RE = re.compile(
    rb'\(\s*(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)\s*\)\s*'
    rb'\(\s*(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)\s*\)\s*'
    rb'\(\s*(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)\s*\)'
)


def main():
    with open(VMF, 'rb') as f:
        data = f.read()

    xs, ys, zs = [], [], []
    floor_like = []   # (z, ymin, ymax, xmin, xmax)

    for m in PLANE_RE.finditer(data):
        g = [float(v) for v in m.groups()]
        p1 = (g[0], g[1], g[2])
        p2 = (g[3], g[4], g[5])
        p3 = (g[6], g[7], g[8])
        for p in (p1, p2, p3):
            xs.append(p[0]); ys.append(p[1]); zs.append(p[2])

        # 判定是否「水平面」：三点 z 相同
        if abs(p1[2] - p2[2]) < 0.01 and abs(p1[2] - p3[2]) < 0.01:
            z = p1[2]
            xmin = min(p1[0], p2[0], p3[0]); xmax = max(p1[0], p2[0], p3[0])
            ymin = min(p1[1], p2[1], p3[1]); ymax = max(p1[1], p2[1], p3[1])
            floor_like.append((z, ymin, ymax, xmin, xmax))

    if not xs:
        print('没解析到任何 plane 顶点，格式与预期不同，不做结论')
        return

    print('几何包围盒（全部 brush 顶点）')
    print('  x: %.1f ~ %.1f' % (min(xs), max(xs)))
    print('  y: %.1f ~ %.1f' % (min(ys), max(ys)))
    print('  z: %.1f ~ %.1f' % (min(zs), max(zs)))
    print('  顶点数 %d' % len(xs))

    print('\n水平面（三点 z 相同），按 z 从低到高，取最低 12 个：')
    print('  %-8s %-14s %-14s %-14s %-14s' % ('z', 'y范围', 'x范围', 'y跨度', 'x跨度'))
    for z, ymin, ymax, xmin, xmax in sorted(floor_like, key=lambda t: t[0])[:12]:
        print('  %-8.1f %-14s %-14s %-14s %-14s' % (
            z,
            '%.0f~%.0f' % (ymin, ymax),
            '%.0f~%.0f' % (xmin, xmax),
            '%.0f' % (ymax - ymin),
            '%.0f' % (xmax - xmin)))

    # 关键判定：存在 y<0 的水平面吗？覆盖到 y 多低？
    below = [t for t in floor_like if t[1] < -50]
    print('\n--- 结论性判定 ---')
    if below:
        lowest_y = min(t[1] for t in below)
        print('  存在 y<-50 的水平面 %d 个，最低覆盖到 y=%.1f' % (len(below), lowest_y))
        print('  → 出生区 y=-200 在几何覆盖范围内')
    else:
        print('  **没有任何水平面覆盖到 y<-50**')
        print('  → 出生区 y=-200 / -300 / -100 全部在地板之外，玩家出生即悬空')


if __name__ == '__main__':
    main()
