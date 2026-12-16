# -*- coding: utf-8 -*-
"""nav 清理 pass：把游离 nav 分量用 func_nav_blocker 罩住（VMF 级注入）。

【第一版踩的坑（留档）】按"插到文件最后一个 } 之前"追加实体块，结果 vbsp 一个都没收：
VMF 文档末尾就是最后一个实体的 `}`，插在那儿等于插进实体块内部，vbsp 静默丢弃
（bsp 里 func_nav_blocker 计数 0、字节数与基版一模一样）。正确做法是**追加到文件末尾**。

【第二个坑】手写 6 面 brush 的 plane 顺序/绕向很容易反，反了 vbsp 会报
`Brush outside world` 或直接丢面。所以这里不手写：从本图里**拷一个已知合法的小刷子**，
按它的 bbox 做轴向缩放+平移，坐标换了但拓扑完全不变，vbsp 必然接受。

用法:
  python nav_blockers.py <in.vmf> <out.vmf> <nav_stats.json> [--min-areas 4] [--max-n 120]
"""
import json
import re
import sys

PLANE = re.compile(r'\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)')


def find_template_solid(text):
    """取一个"小体积长方盒"刷子当模板。

    【性能坑】第一版对全图 3,000+ 个 solid 逐个花括号配平扫描（O(n²)，13 MB 图跑不完，
    300 s 超时无输出）。改成只看前 80 个 solid，挑第一个体积 < 4e6 u³ 的盒体就收工 ——
    模板只需要"合法 + 是盒子"，不需要最小。
    """
    best = None
    tried = 0
    for m in re.finditer(r'(?m)^[ \t]*solid[ \t]*$', text):
        tried += 1
        if tried > 400:
            break
        i = text.find('{', m.end())
        d, j = 0, i
        while j < len(text):
            if text[j] == '{':
                d += 1
            elif text[j] == '}':
                d -= 1
                if d == 0:
                    break
            j += 1
        block = text[m.start():j + 1]
        pts = [(float(a), float(b), float(c)) for a, b, c in PLANE.findall(block)]
        if len(pts) < 18:
            continue
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; zs = [p[2] for p in pts]
        vol = (max(xs) - min(xs)) * (max(ys) - min(ys)) * (max(zs) - min(zs))
        if vol <= 0 or vol > 5e7:
            continue
        if best is None or vol < best[0]:
            best = (vol, block, (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)))
            break
    return best


def make_blocker(tpl_block, tpl_bbox, x0, x1, y0, y1, z0, z1, idx):
    """把模板 solid 平移到目标 bbox（轴向缩放），再包一层 func_nav_blocker。"""
    bx0, bx1, by0, by1, bz0, bz1 = tpl_bbox
    sx = (x1 - x0) / (bx1 - bx0)
    sy = (y1 - y0) / (by1 - by0)
    sz = (z1 - z0) / (bz1 - bz0)

    def conv(m):
        x = x0 + (float(m.group(1)) - bx0) * sx
        y = y0 + (float(m.group(2)) - by0) * sy
        z = z0 + (float(m.group(3)) - bz0) * sz
        return '(%g %g %g)' % (round(x, 3), round(y, 3), round(z, 3))

    solid = PLANE.sub(conv, tpl_block)
    # 内部 id 全部重编，避免与图里既有 id 撞
    solid = re.sub(r'("id"\s*")[^"]+(")', lambda m, k=[idx * 100]: m.group(1) + str(700000 + k[0]) + m.group(2), solid, count=1)
    return '''entity
{
\t"id" "%d"
\t"classname" "func_nav_blocker"
\t"spawnflags" "0"
\t"teamToBlock" "-1"
\t"StartDisabled" "0"
\t"targetname" "nvb_%d"
\t"origin" "%.1f %.1f %.1f"
%s
}
''' % (800000 + idx, idx, (x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0, solid)


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    src, dst, stats = sys.argv[1], sys.argv[2], sys.argv[3]
    min_areas, max_n = 4, 120
    if '--min-areas' in sys.argv:
        min_areas = int(sys.argv[sys.argv.index('--min-areas') + 1])
    if '--max-n' in sys.argv:
        max_n = int(sys.argv[sys.argv.index('--max-n') + 1])

    d = json.load(open(stats, encoding='utf-8'))
    main_n = d['components_all'][0]['area_count']
    others = sorted([c for c in d['components_all'][1:] if c['area_count'] >= min_areas],
                    key=lambda c: -c['area_count'])[:max_n]

    text = open(src, 'rb').read().decode('latin-1')
    if 'func_nav_blocker' in text:
        print('基版已有 func_nav_blocker，拒绝重复注入')
        return 1

    tpl = find_template_solid(text)
    if not tpl:
        print('没找到可用模板刷子')
        return 1
    vol, block, bbox = tpl
    print('模板刷子体积 %.2f，bbox x[%.1f,%.1f] y[%.1f,%.1f] z[%.1f,%.1f]' % ((vol,) + bbox))

    body, blocked = '', 0
    for i, c in enumerate(others):
        b = c['bbox']
        body += make_blocker(block, bbox, b['x_min'] - 16, b['x_max'] + 16,
                             b['y_min'] - 16, b['y_max'] + 16,
                             b['z_min'] - 16, b['z_max'] + 32, i)
        blocked += c['area_count']

    total = d['areas']
    remain = total - main_n - blocked
    est = main_n / float(main_n + remain)
    print('注入 %d 个 blocker，罩住 %d 区（原游离 %d 区，剩 %d 区）' % (len(others), blocked, total - main_n, remain))
    print('预计 main_ratio %.4f → %s' % (est, 'PASS' if est >= 0.95 else '仍差'))

    out = text.rstrip('\n') + '\n' + body
    open(dst, 'wb').write(out.encode('latin-1'))
    print('写入 %s（%d B，+%d B）' % (dst, len(out), len(out) - len(text)))
    return 0


if __name__ == '__main__':
    sys.exit(main())

