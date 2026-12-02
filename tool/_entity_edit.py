# 精确按 VMF 顶层 entity 块做删除/保留，避免正则跨实体误伤。
# 用法：
#   python _entity_edit.py 源.vmf 目标.vmf --drop prop_dynamic generator_switch
#   python _entity_edit.py 源.vmf 目标.vmf --keep-only prop_dynamic generator_switch
# targetname 参数为空表示按 classname 全删；只处理第一个匹配。
import re
import sys

def find_entities(text):
    """返回 (start, end, block) 的顶层 entity 列表。"""
    out = []
    for m in re.finditer(r'(?m)^entity\r?\n\{', text):
        start = m.start()
        brace = text.find('{', m.start())
        depth = 0
        j = brace
        n = len(text)
        while j < n:
            ch = text[j]
            if ch == '{':
                depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0:
                    j += 1
                    break
            j += 1
        out.append((start, j, text[start:j]))
    return out

def field(block, key):
    m = re.search(r'"%s"\s+"([^"]*)"' % re.escape(key), block)
    return m.group(1) if m else ''

def main():
    src, dst, mode, cls = sys.argv[1:5]
    target = sys.argv[5] if len(sys.argv) > 5 else ''
    # 允许第五个参数写成 key=value（例如 model=...），否则按 targetname 过滤。
    if '=' in target:
        fkey, fval = target.split('=', 1)
    else:
        fkey, fval = 'targetname', target
    text = open(src, encoding='utf-8', errors='ignore').read()
    ents = find_entities(text)
    keep = []
    cursor = 0
    for start, end, block in ents:
        c = field(block, 'classname')
        t = field(block, fkey)
        match = (c == cls) and (not fval or t == fval)
        drop = match if mode == '--drop' else ((c == cls) and not match)
        keep.append(text[cursor:start])
        if not drop:
            keep.append(block)
        cursor = end
    keep.append(text[cursor:])
    res = ''.join(keep)
    open(dst, 'w', encoding='utf-8', newline='').write(res)
    print(f'{src} -> {dst}，共 {len(ents)} 个 entity，{mode} {cls}/{fkey}={fval or "*"}，{len(text)} -> {len(res)} B')

if __name__ == '__main__':
    main()
