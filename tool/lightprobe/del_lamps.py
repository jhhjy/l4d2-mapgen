# -*- coding: utf-8 -*-
"""按 origin 精确删除 light 实体（用于撤掉"加了反而把巷子打爆"的补光）。

【为什么写】R561 实测：D3_05 那条玻璃巷本身已经有自发光玻璃（pin27 无灯时右向就有 107.42），
我在 pin32 又在巷里加了 4 盏 170 的灯，结果右向升到 185、过曝 7.45% —— 灯是多余的，必须能整块撤掉。
删实体比把亮度拧到 0 干净：不留 4 个空实体，也不会给 vrad 多 4 个光源。

用法:
  python del_lamps.py <in.vmf> <out.vmf> "x,y,z;x,y,z;..."
匹配容差 1.0u（origin 文本与预期可能差 0.1）。
"""
import re
import sys

TOL = 1.0


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    src, dst, spec = sys.argv[1], sys.argv[2], sys.argv[3]
    targets = []
    for chunk in spec.split(';'):
        chunk = chunk.strip()
        if not chunk:
            continue
        x, y, z = [float(v) for v in chunk.split(',')]
        targets.append((x, y, z))

    text = open(src, 'rb').read().decode('latin-1')
    # 逐个 entity 块扫描（BSP/VMF 里都是 entity { ... } 顶层块）
    out = []
    pos = 0
    removed = 0
    hit_names = []
    for m in re.finditer(r'(?m)^entity\s*\n\s*\{', text):
        start = m.start()
        if start < pos:
            continue
        # 找配平
        i = m.end()
        depth = 1
        while i < len(text) and depth > 0:
            if text[i] == '{':
                depth += 1
            elif text[i] == '}':
                depth -= 1
            i += 1
        block = text[start:i]
        org = re.search(r'"origin"\s+"([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)"', block)
        cls = re.search(r'"classname"\s+"([^"]+)"', block)
        drop = False
        if org and cls and cls.group(1) == 'light':
            ox, oy, oz = float(org.group(1)), float(org.group(2)), float(org.group(3))
            for tx, ty, tz in targets:
                if abs(ox - tx) <= TOL and abs(oy - ty) <= TOL and abs(oz - tz) <= TOL:
                    drop = True
                    hit_names.append('(%.1f, %.1f, %.1f)' % (ox, oy, oz))
                    break
        if drop:
            removed += 1
            # 连它后面的空行一起吃掉
            j = i
            while j < len(text) and text[j] in '\r\n':
                j += 1
            out.append(text[pos:start])
            pos = j
        else:
            out.append(text[pos:i])
            pos = i
    out.append(text[pos:])
    new = ''.join(out)
    open(dst, 'wb').write(new.encode('latin-1'))

    print('删除 light %d 盏（目标 %d 个）' % (removed, len(targets)))
    for n in hit_names:
        print('   已删 ' + n)
    if removed < len(targets):
        print('   警告：有 %d 个目标没匹配上，请核对坐标' % (len(targets) - removed))
    print('字节 %d → %d' % (len(text.encode('latin-1')), len(new.encode('latin-1'))))
    return 0


if __name__ == '__main__':
    sys.exit(main())