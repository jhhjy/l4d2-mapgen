# -*- coding: utf-8 -*-
"""
R560 材质替换器：把 VMF 里指定材质的 side 整体换成另一种材质，几何与 UV 一律不动。

用途（本案）
-----------
`glass/urban_glass_03` 的 VMT 带 `$translucent 1`（VPK 内实读得到），
所以那 240 个面是半透明的：镜头看过去，看到的是楼里没灯的虚空，
不是"玻璃没吃光"。往正面打灯抬不动它（pin15 实测只抬 +5~+9，且是全帧均匀抬，
说明灯的贡献全走了间接光，玻璃那层黑没变）。

替代方案：把这 240 个面换成本项目自有的 `coord2map/window_glass`
（LightmappedGeneric、不透明、无 translucent），让它正常吃 lightmap。
UV 缩放两边都是 0.25，换完贴图密度不变，不会拉伸。

安全性
------
- 只改 `"material"` 那一行的值，不碰 plane/uaxis/vaxis/rotation
- 落盘前断言：替换次数等于预期、material 总行数不变、花括号配平

用法
----
python material_swap.py <in.vmf> <out.vmf> --from glass/urban_glass_03 --to coord2map/window_glass --expect 240
"""
import hashlib
import re
import sys


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def main():
    if len(sys.argv) < 5:
        print(__doc__)
        return 2
    src, dst = sys.argv[1], sys.argv[2]

    def arg(name, default=None):
        return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default

    frm, to = arg('--from'), arg('--to')
    expect = arg('--expect')
    expect = int(expect) if expect is not None else None
    if not frm or not to:
        print(__doc__)
        return 2

    text = open(src, 'rb').read().decode('latin-1')
    total_before = len(re.findall(r'"material"\s+"[^"]+"', text))
    n = [0]

    def repl(m):
        if m.group(1) != frm:
            return m.group(0)
        n[0] += 1
        return '"material" "%s"' % to

    out = re.sub(r'"material"\s+"([^"]+)"', repl, text)
    total_after = len(re.findall(r'"material"\s+"[^"]+"', out))
    brace_ok = out.count('{') == out.count('}')
    ok = (total_before == total_after) and brace_ok and (expect is None or n[0] == expect)

    print('替换 %d 个面：%s → %s' % (n[0], frm, to))
    print('material 行数 %d → %d   花括号 %s' % (total_before, total_after, 'OK' if brace_ok else 'FAIL'))
    if not ok:
        print('断言未通过，不落盘。')
        return 4

    open(dst, 'wb').write(out.encode('latin-1'))
    print('已写入', dst)
    print('大小   =', len(out.encode('latin-1')))
    print('sha256 =', sha256_of(dst))
    return 0


if __name__ == '__main__':
    sys.exit(main())