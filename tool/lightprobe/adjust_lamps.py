# -*- coding: utf-8 -*-
"""改写 VMF 里"指定 origin 的 light 实体"的 _light 亮度与 _distance。

用途：补光迭代。每次只拧几盏灯的亮度/射程，不想重新生成整份 VMF。

用法:
  python adjust_lamps.py <in.vmf> <out.vmf> <x,y,z,brightness,distance[,...]>
例:
  python adjust_lamps.py a.vmf b.vmf "3050,1000,490,170,600;3050,1150,490,170,600"
"""
import re
import sys


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    src, dst = sys.argv[1], sys.argv[2]
    specs = []
    for chunk in sys.argv[3].split(';'):
        chunk = chunk.strip()
        if not chunk:
            continue
        x, y, z, b, d = [float(v) for v in chunk.split(',')]
        specs.append((x, y, z, int(b), int(d)))

    text = open(src, 'rb').read().decode('latin-1')
    lines = text.split('\n')

    changed = 0
    for x, y, z, b, d in specs:
        # 找到该 origin 所在的 entity 块（往后 30 行内一定有 _light/_distance）
        target = '"origin" "%.1f %.1f %.1f"' % (x, y, z)
        idx = None
        for i, ln in enumerate(lines):
            if ln.strip() == target:
                idx = i
                break
        if idx is None:
            # 试整数写法
            target2 = '"origin" "%g %g %g"' % (x, y, z)
            for i, ln in enumerate(lines):
                if ln.strip() == target2:
                    idx = i
                    break
        if idx is None:
            print('  找不到 origin %s' % target)
            continue
        touched = 0
        for i in range(max(0, idx - 6), min(len(lines), idx + 12)):
            m = re.match(r'^(\s*"_light(HDR)?"\s+")(\d+ \d+ \d+ )(\d+)("\s*)$', lines[i])
            if m:
                lines[i] = '%s%s%d%s' % (m.group(1), m.group(3), b, m.group(5))
                touched += 1
                continue
            m = re.match(r'^(\s*"_distance"\s+")(\d+)("\s*)$', lines[i])
            if m:
                lines[i] = '%s%d%s' % (m.group(1), d, m.group(3))
                touched += 1
        if touched:
            changed += 1
            print('  (%.1f,%.1f,%.1f) 亮度→%d 距离→%d（改 %d 行）' % (x, y, z, b, d, touched))
        else:
            print('  (%.1f,%.1f,%.1f) 没找到可改的键' % (x, y, z))

    out = '\n'.join(lines)
    open(dst, 'wb').write(out.encode('latin-1'))
    print('写入 %s，命中 %d/%d 盏' % (dst, changed, len(specs)))
    return 0 if changed == len(specs) else 1


if __name__ == '__main__':
    sys.exit(main())