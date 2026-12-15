# -*- coding: utf-8 -*-
"""
R560：窗玻璃三件事一次做完（pin27）。

为什么写
--------
`window_glass_lit` 加上白 mask 后，七张玻璃黑帧全部过了 40（44.1~104.6），
但图看起来是一整面**糊掉的米色发光板**——因为那 240 个大面用的是 scale=1.0
（一张 512 贴图铺 512u≈13m），窗格被拉成一格 5m，细节全糊。

这三件事：
1. 材质换成 `coord2map/window_glass_lit`（自发光版）
2. 只对 scale=1.0 的面把 uaxis/vaxis 的 scale 改成 0.25（和另外 456 个小窗一致，一格≈1m）
3. lightmapscale 32 → 16（默认值，让这面墙的光更细，别一块一块）

用法
----
python tune_glass.py <输入vmf> <输出vmf> [目标scale=0.25] [目标lightmapscale=16]
"""
import re
import sys

MAT_OLD = 'coord2map/window_glass'
MAT_NEW = 'coord2map/window_glass_lit'

# side { ... } 整块；内部不含花括号
SIDE_RE = re.compile(r'(side\s*\{)([^{}]*?)(\n\t\})')
AXIS_RE = re.compile(r'("(?:u|v)axis"\s+")\[\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*\]\s+([-\d.]+)(")')


def fix_side(body, target_scale):
    """改一个 side 块里的 scale 与 lightmapscale，返回 (新文本, 改了轴几个, 改了光图没)。"""
    n_axis = [0]

    def repl(m):
        head, sx, sy, sz, shift, scale, tail = m.groups()
        if abs(float(scale) - 1.0) < 1e-6:
            n_axis[0] += 1
            return '%s[%s %s %s %s] %s%s' % (head, sx, sy, sz, shift, ('%g' % target_scale), tail)
        return m.group(0)

    body2 = AXIS_RE.sub(repl, body)

    lms = 0

    def repl_lm(m):
        nonlocal lms
        lms += 1
        return '"lightmapscale" "16"'

    body2 = re.sub(r'"lightmapscale"\s+"(\d+)"', repl_lm, body2)
    return body2, n_axis[0], lms


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    src, dst = sys.argv[1], sys.argv[2]
    target_scale = float(sys.argv[3]) if len(sys.argv) > 3 else 0.25

    text = open(src, 'rb').read().decode('latin-1')

    stat = {'sides': 0, 'axis': 0, 'lm': 0}

    def repl_side(m):
        head, body, tail = m.group(1), m.group(2), m.group(3)
        if '"material" "%s"' % MAT_OLD not in body:
            return m.group(0)
        stat['sides'] += 1
        body = body.replace('"material" "%s"' % MAT_OLD, '"material" "%s"' % MAT_NEW)
        body2, na, nl = fix_side(body, target_scale)
        stat['axis'] += na
        stat['lm'] += nl
        return head + body2 + tail

    out = SIDE_RE.sub(repl_side, text)
    open(dst, 'wb').write(out.encode('latin-1'))

    print('处理 window_glass 面 %d 个' % stat['sides'])
    print('  改 UV scale → %g 的轴数：%d' % (target_scale, stat['axis']))
    print('  lightmapscale → 16 的 side 数：%d' % stat['lm'])
    print('写入 %s' % dst)
    print('大小 %d' % len(out))
    return 0


if __name__ == '__main__':
    sys.exit(main())