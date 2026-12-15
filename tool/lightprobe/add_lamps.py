# -*- coding: utf-8 -*-
"""往 VMF 末尾追加 light 实体（通用版，替代写死的 fill_lights.py）。

【R560 教训】必须追加到文件末尾，不能插到最后一个 '}' 之前：
这份 VMF 末尾是最后一个 light 实体，最后那个 '}' 是"那盏灯"的收尾，
插进去会变成灯内部键，实体不生效、bsp 大小不变。

用法:
  python add_lamps.py <in.vmf> <out.vmf> "x,y,z,brightness,distance,fifty[;...]"
"""
import sys

TMPL = '''entity
{{
	"id" "{idnum}"
	"classname" "light"
	"origin" "{x:.1f} {y:.1f} {z:.1f}"
	"_light" "255 244 226 {b}"
	"_lightHDR" "255 244 226 {b}"
	"_distance" "{d}"
	"_fifty_percent_distance" "{f}"
	"spawnflags" "0"
}}
'''


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    src, dst, spec = sys.argv[1], sys.argv[2], sys.argv[3]
    items = []
    for chunk in spec.split(';'):
        chunk = chunk.strip()
        if not chunk:
            continue
        x, y, z, b, d, f = [float(v) for v in chunk.split(',')]
        items.append((x, y, z, int(b), int(d), int(f)))

    text = open(src, 'rb').read().decode('latin-1')
    blocks = ''.join(TMPL.format(idnum=930001 + i, x=x, y=y, z=z, b=b, d=d, f=f)
                     for i, (x, y, z, b, d, f) in enumerate(items))
    out = text.rstrip() + '\n\n' + blocks
    open(dst, 'wb').write(out.encode('latin-1'))

    print('写入 %s，追加 %d 盏' % (dst, len(items)))
    for x, y, z, b, d, f in items:
        print('   (%.1f, %.1f, %.1f) 亮度 %d 距离 %d' % (x, y, z, b, d))
    print('字节数 %d' % len(out.encode('latin-1')))
    return 0


if __name__ == '__main__':
    sys.exit(main())