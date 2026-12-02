# 从 VMF 中过滤实体：按 classname + targetname 删除，或只保留某个 targetname。
# 用法示例：
#   python _filter_vmf.py 源.vmf 目标.vmf --drop prop_dynamic TruckProp
#   python _filter_vmf.py 源.vmf 目标.vmf --keep-only prop_dynamic TruckProp
import re
import sys

def iter_entities(text):
    pos = 0
    n = len(text)
    while pos < n:
        m = re.compile(r'(?m)^entity\r?\n\{').search(text, pos)
        if not m:
            yield text[pos:], None
            return
        yield text[pos:m.start()], None
        start = m.start()
        brace = text.find('{', start)
        depth = 0
        j = brace
        while j < n:
            if text[j] == '{':
                depth += 1
            elif text[j] == '}':
                depth -= 1
                if depth == 0:
                    j += 1
                    break
            j += 1
        yield text[start:j], text[start:j]
        pos = j

def field(block, key):
    m = re.search(r'"%s"\s+"([^"]*)"' % re.escape(key), block)
    return m.group(1) if m else ''

def main():
    src, dst = sys.argv[1], sys.argv[2]
    mode = sys.argv[3]
    cls = sys.argv[4]
    target = sys.argv[5] if len(sys.argv) > 5 else ''
    text = open(src, encoding='utf-8', errors='ignore').read()
    out = []
    for pre, block in iter_entities(text):
        out.append(pre)
        if block is None:
            continue
        c = field(block, 'classname')
        t = field(block, 'targetname')
        match = (c == cls) and (t == target if target else True)
        if mode == '--drop':
            drop = match
        elif mode == '--keep-only':
            drop = (c == cls) and not match
        else:
            raise SystemExit('mode 只能是 --drop / --keep-only')
        if not drop:
            out.append(block)
    res = ''.join(out)
    open(dst, 'w', encoding='utf-8', newline='').write(res)
    print(f'{src} -> {dst}，{mode} {cls}/{target or "*"}')


if __name__ == '__main__':
    main()
