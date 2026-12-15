# -*- coding: utf-8 -*-
"""删掉指定包围盒的 solid（用于把设计线的门基带清理合进灯光最新版）。

为什么要单独写
--------------
设计线在 pin30 上删了 brush#580（12u 砖基带，6 个面里 4 个与相邻混凝土块共面，
是 z-fighting 的标准配方），但 pin32 的灯光改动是另一条分支。这里按包围盒精确匹配删同一笔，
不 import 生成脚本，纯文本块处理，删完打印删掉的字节数用于对账（设计线报的是 1,702 B）。

用法: python delete_solid.py <in.vmf> <out.vmf> x0 y0 z0 x1 y1 z1
"""
import re
import sys


def main():
    if len(sys.argv) < 9:
        print(__doc__)
        return 2
    src, dst = sys.argv[1], sys.argv[2]
    box = [float(v) for v in sys.argv[3:9]]
    x0, y0, z0, x1, y1, z1 = box

    text = open(src, 'rb').read().decode('latin-1')
    lines = text.split('\n')

    kept = []
    removed = []
    i = 0
    n = len(lines)
    while i < n:
        if lines[i].strip() == 'solid':
            j = i
            depth = 0
            started = False
            while j < n:
                depth += lines[j].count('{')
                if lines[j].count('{'):
                    started = True
                depth -= lines[j].count('}')
                if started and depth <= 0:
                    break
                j += 1
            block = lines[i:j + 1]
            txt = '\n'.join(block)
            pts = [(float(a), float(b), float(c)) for a, b, c in
                   re.findall(r'\(\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*\)', txt)]
            hit = False
            if pts:
                xs = [p[0] for p in pts]
                ys = [p[1] for p in pts]
                zs = [p[2] for p in pts]
                hit = (abs(min(xs) - x0) < 0.05 and abs(max(xs) - x1) < 0.05 and
                       abs(min(ys) - y0) < 0.05 and abs(max(ys) - y1) < 0.05 and
                       abs(min(zs) - z0) < 0.05 and abs(max(zs) - z1) < 0.05)
            if hit:
                removed.append((i, j, len(txt.encode('latin-1'))))
            else:
                kept.extend(block)
            i = j + 1
        else:
            kept.append(lines[i])
            i += 1

    out = '\n'.join(kept)
    open(dst, 'wb').write(out.encode('latin-1'))
    print('写入 %s' % dst)
    print('原始 %d B → 新 %d B（差 %d B）' % (
        len(text.encode('latin-1')), len(out.encode('latin-1')),
        len(text.encode('latin-1')) - len(out.encode('latin-1'))))
    print('删除 solid %d 笔：%s' % (len(removed), removed))
    if not removed:
        print('【警告】没匹配到，检查包围盒参数')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())