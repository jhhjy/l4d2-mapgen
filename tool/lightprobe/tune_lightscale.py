# -*- coding: utf-8 -*-
"""改 light_environment 的 `_lightscaleHDR`（全局 HDR 光强乘子）。

【为什么单独写一个】`tune_ambient.py` 只管 `_ambient`/`_light`（已证伪的杠杆），
而 `_lightscaleHDR` 是 R561 验证过的唯一全局杠杆：1.0→1.15 时 pin30 的 36 张从
80 出头进到 101.78。改它必须留痕（改了几处、旧值→新值），否则后面复现不了。

用法:
  python tune_lightscale.py <in.vmf> <out.vmf> <新值>
"""
import re
import sys


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    src, dst, new = sys.argv[1], sys.argv[2], sys.argv[3]
    text = open(src, 'rb').read().decode('latin-1')
    pat = re.compile(r'("_lightscaleHDR"\s*")([^"]*)(")')
    hits = pat.findall(text)
    if not hits:
        # 没有这个键就补在 _lightHDR 后面（必须在 light_environment 块内）
        m = re.search(r'("_lightHDR"\s*"[^"]*"\n)', text)
        if not m:
            print('既没有 _lightscaleHDR 也没有 _lightHDR，放弃')
            return 1
        text = text[:m.end()] + '\t\t"_lightscaleHDR" "%s"\n' % new + text[m.end():]
        open(dst, 'wb').write(text.encode('latin-1'))
        print('新增 _lightscaleHDR=%s' % new)
        return 0
    old = hits[0][1]
    text = pat.sub(lambda m: m.group(1) + new + m.group(3), text)
    open(dst, 'wb').write(text.encode('latin-1'))
    print('_lightscaleHDR %s → %s（命中 %d 处）' % (old, new, len(hits)))
    print('字节 %d' % len(text.encode('latin-1')))
    return 0


if __name__ == '__main__':
    sys.exit(main())